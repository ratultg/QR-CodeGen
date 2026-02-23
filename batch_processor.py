"""
Batch QR Code Processing Module
Handles batch generation, validation, and reporting
"""
##DEV: Md Rashid Alam
##VERSION: 1.0.0
##LICENSE: MIT
##Date: 2024-06-01
##All rights reserved.
import os
import time
import pandas as pd
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from qr_utils import (
    validate_url_format,
    sanitize_filename,
    generate_qr,
    save_qr_image,
    debug_print,
    ERROR_CORRECT_DICT,
    SUPPORTED_FORMATS,
    QR_DATA_WARNING_THRESHOLD
)


class ValidationReport:
    """Enhanced validation report with detailed statistics"""
    
    def __init__(self):
        self.total_rows = 0
        self.valid_rows = 0
        self.warnings = []
        self.errors = []
        self.duplicate_filenames = []
        self.invalid_urls = []
        self.missing_logos = []
        self.too_long_data = []
    
    def has_errors(self):
        """Check if there are any critical errors"""
        return len(self.errors) > 0 or len(self.invalid_urls) > 0
    
    def has_warnings(self):
        """Check if there are any warnings"""
        return (len(self.warnings) > 0 or len(self.duplicate_filenames) > 0 or 
                len(self.missing_logos) > 0 or len(self.too_long_data) > 0)
    
    def get_summary(self):
        """Get formatted summary string"""
        summary = [f"Total rows: {self.total_rows}"]
        summary.append(f"Valid rows: {self.valid_rows}")
        
        if self.errors:
            summary.append(f"Errors: {len(self.errors)}")
        if self.warnings:
            summary.append(f"Warnings: {len(self.warnings)}")
        if self.duplicate_filenames:
            summary.append(f"Duplicate filenames: {len(self.duplicate_filenames)}")
        if self.invalid_urls:
            summary.append(f"Invalid URLs: {len(self.invalid_urls)}")
        
        return "\n".join(summary)
    
    def save_to_file(self, output_dir):
        """Save detailed report to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = os.path.join(output_dir, f"validation_report_{timestamp}.txt")
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write("QR CODE BATCH PROCESSING VALIDATION REPORT\n")
            f.write("=" * 70 + "\n\n")
            f.write(self.get_summary() + "\n\n")
            
            if self.errors:
                f.write("\n--- ERRORS ---\n")
                for error in self.errors:
                    f.write(f"  • {error}\n")
            
            if self.invalid_urls:
                f.write("\n--- INVALID URLS/DATA ---\n")
                for invalid in self.invalid_urls:
                    f.write(f"  • {invalid}\n")
            
            if self.duplicate_filenames:
                f.write("\n--- DUPLICATE FILENAMES ---\n")
                for duplicate in self.duplicate_filenames:
                    f.write(f"  • {duplicate}\n")
            
            if self.warnings:
                f.write("\n--- WARNINGS ---\n")
                for warning in self.warnings:
                    f.write(f"  • {warning}\n")
            
            if self.missing_logos:
                f.write("\n--- MISSING LOGOS ---\n")
                for missing in self.missing_logos:
                    f.write(f"  • {missing}\n")
            
            if self.too_long_data:
                f.write("\n--- LONG DATA (May be complex) ---\n")
                for long_data in self.too_long_data:
                    f.write(f"  • {long_data}\n")
        
        return report_path


def validate_batch_data(df, default_logo_path=None):
    """
    Validate batch data comprehensively
    Efficiency: Single pass through data with optimized checks
    Returns: ValidationReport object
    """
    report = ValidationReport()
    report.total_rows = len(df)
    
    filenames_seen = {}
    has_logo_col = df.shape[1] > 2
    has_custom_name_col = df.shape[1] > 3

    def _to_str(value):
        if pd.isna(value):
            return ""
        return str(value).strip()

    for row_num, row in enumerate(df.itertuples(index=False, name=None), start=1):
        has_error = False
        name = _to_str(row[0]) if len(row) > 0 else ""
        if not name:
            report.errors.append(f"Row {row_num}: Missing name")
            has_error = True

        link = _to_str(row[1]) if len(row) > 1 else ""
        if not link:
            report.errors.append(f"Row {row_num}: Missing link/data")
            has_error = True
        else:
            is_valid, msg = validate_url_format(link)
            if not is_valid:
                report.invalid_urls.append(f"Row {row_num} ({name}): {msg}")
                has_error = True
            elif "missing protocol" in msg.lower():
                report.warnings.append(f"Row {row_num} ({name}): {msg}")

            if len(link) > QR_DATA_WARNING_THRESHOLD:
                report.too_long_data.append(
                    f"Row {row_num} ({name}): Data is {len(link)} characters"
                )

        if has_logo_col and len(row) > 2:
            logo_path = _to_str(row[2])
            if logo_path and not os.path.exists(logo_path):
                report.missing_logos.append(
                    f"Row {row_num} ({name}): Logo not found at '{logo_path}'"
                )

        if not has_error and name:
            output_filename_base = name
            if has_custom_name_col and len(row) > 3:
                custom_name = _to_str(row[3])
                if custom_name:
                    output_filename_base = custom_name

            safe_name = sanitize_filename(output_filename_base)

            if safe_name in filenames_seen:
                prev_row, prev_name = filenames_seen[safe_name]
                report.duplicate_filenames.append(
                    f"'{safe_name}' - Row {row_num} ({name}) conflicts with "
                    f"Row {prev_row} ({prev_name})"
                )
            else:
                filenames_seen[safe_name] = (row_num, name)

        if not has_error:
            report.valid_rows += 1
    
    return report


def _profile_enabled():
    return os.getenv("QR_PROFILE", "").strip().lower() in ("1", "true", "yes")


def _parallel_workers(total_rows):
    raw_value = os.getenv("QR_PARALLEL", "").strip().lower()
    if raw_value in ("", "0", "false", "no"):
        return 0
    if raw_value == "auto":
        return max(1, (os.cpu_count() or 1) - 1)
    if raw_value.isdigit():
        return max(0, int(raw_value))
    return 0


def _process_row_task(task):
    """Worker task for parallel batch generation."""
    (
        row_num,
        name,
        link,
        logo_path,
        output_filepath,
        error_correction,
        fill_color,
        back_color,
        box_size,
        output_format_key,
    ) = task

    if not name or not link:
        return False, (row_num, name or "Unknown", "Empty name or link"), 0.0

    start = time.perf_counter()
    try:
        img = generate_qr(link, error_correction, fill_color, back_color, logo_path, box_size)
        save_qr_image(img, output_filepath, output_format_key)
        elapsed = time.perf_counter() - start
        return True, None, elapsed
    except Exception as e:
        elapsed = time.perf_counter() - start
        return False, (row_num, name or "Unknown", str(e)), elapsed


def process_batch_qr(df, output_dir, error_correction, fill_color, back_color,
                     default_logo_path, output_format_key, box_size=10, progress_callback=None):
    """
    Process batch QR code generation
    Efficiency: Minimized UI updates, optimized I/O operations
    
    Args:
        df: DataFrame with batch data
        output_dir: Output directory path
        error_correction: QR error correction level
        fill_color: QR foreground color
        back_color: QR background color    
        default_logo_path: Default logo path (can be None)
        output_format_key: Output format (PNG, JPEG, BMP)
        box_size: Size of each QR code module in pixels (default: 10)
        progress_callback: Optional callback(current, total, name) for progress
    
    Returns:
        (generated_count, failed_count, failed_items)
    """
    output_ext = SUPPORTED_FORMATS[output_format_key]
    total_rows = len(df)
    generated_count = 0
    failed_count = 0
    failed_items = []
    has_logo_col = df.shape[1] > 2
    has_custom_name_col = df.shape[1] > 3

    profile = _profile_enabled()
    profile_start = time.perf_counter() if profile else None
    prep_start = time.perf_counter() if profile else None

    def _to_str(value):
        if pd.isna(value):
            return ""
        return str(value).strip()

    try:
        existing_names = {
            os.path.splitext(filename)[0]
            for filename in os.listdir(output_dir)
            if filename.lower().endswith(output_ext)
        }
    except FileNotFoundError:
        existing_names = set()

    used_names = set(existing_names)
    name_counters = {}

    tasks = []
    for idx, row in enumerate(df.itertuples(index=False, name=None), start=1):
        name = _to_str(row[0]) if len(row) > 0 else ""
        link = _to_str(row[1]) if len(row) > 1 else ""

        current_logo_path = default_logo_path
        if has_logo_col and len(row) > 2:
            specific_logo = _to_str(row[2])
            if os.path.exists(specific_logo):
                current_logo_path = specific_logo
                debug_print(f"Using specific logo for row {idx}: {specific_logo}")

        output_filename_base = name
        if has_custom_name_col and len(row) > 3:
            custom_name = _to_str(row[3])
            if custom_name:
                output_filename_base = custom_name
                debug_print(f"Using custom filename for row {idx}: {output_filename_base}")

        safe_name = sanitize_filename(output_filename_base)
        if not safe_name:
            safe_name = f"qr_code_{idx}"

        if safe_name in used_names:
            counter = name_counters.get(safe_name, 1)
            candidate = f"{safe_name}_{counter}"
            while candidate in used_names:
                counter += 1
                candidate = f"{safe_name}_{counter}"
            name_counters[safe_name] = counter + 1
            safe_name = candidate
        used_names.add(safe_name)

        output_filepath = os.path.join(output_dir, f"{safe_name}{output_ext}")
        tasks.append(
            (
                idx,
                name,
                link,
                current_logo_path,
                output_filepath,
                error_correction,
                fill_color,
                back_color,
                box_size,
                output_format_key,
            )
        )

    prep_elapsed = time.perf_counter() - prep_start if profile else 0.0

    workers = _parallel_workers(total_rows)
    use_parallel = workers > 1 and total_rows >= 4
    worker_times = []

    if use_parallel:
        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(_process_row_task, task): task for task in tasks}
            for future in as_completed(futures):
                success, failed_item, elapsed = future.result()
                worker_times.append(elapsed)
                completed += 1
                if progress_callback:
                    progress_callback(completed, total_rows, "")
                if success:
                    generated_count += 1
                else:
                    failed_count += 1
                    failed_items.append(failed_item)
    else:
        for task in tasks:
            success, failed_item, elapsed = _process_row_task(task)
            worker_times.append(elapsed)
            if progress_callback:
                progress_callback(task[0], total_rows, task[1])
            if success:
                generated_count += 1
            else:
                failed_count += 1
                failed_items.append(failed_item)

    if profile:
        total_elapsed = time.perf_counter() - profile_start
        gen_elapsed = sum(worker_times)
        avg_row = (gen_elapsed / len(worker_times)) if worker_times else 0.0
        max_row = max(worker_times) if worker_times else 0.0
        debug_print(
            "Batch profile: "
            f"rows={total_rows}, prep={prep_elapsed:.3f}s, "
            f"work_sum={gen_elapsed:.3f}s, avg_row={avg_row:.4f}s, "
            f"max_row={max_row:.4f}s, total={total_elapsed:.3f}s, "
            f"parallel={use_parallel}"
        )
    
    return generated_count, failed_count, failed_items


def save_failure_report(failed_items, output_dir):
    """Save report of failed items"""
    if not failed_items:
        return None
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = os.path.join(output_dir, f"failed_items_{timestamp}.txt")
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("=" * 70 + "\n")
        f.write("FAILED QR CODE GENERATION ITEMS\n")
        f.write("=" * 70 + "\n\n")
        f.write(f"Total failed: {len(failed_items)}\n\n")
        
        for row_num, name, reason in failed_items:
            f.write(f"Row {row_num}: {name}\n")
            f.write(f"  Reason: {reason}\n\n")
    
    return report_path
