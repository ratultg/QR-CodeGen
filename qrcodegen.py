"""
Advanced QR Code Generator - Main Application
Refactored for better maintainability and efficiency
"""

import customtkinter as ctk
import tkinter.filedialog as fd
import tkinter.messagebox as mb
from PIL import Image, ImageTk
import pandas as pd
import os

# Import our modules
from qr_utils import (
    generate_qr, save_qr_image, build_vcard, validate_hex_color,
    debug_print, ERROR_CORRECT_DICT, SUPPORTED_FORMATS
)
from batch_processor import validate_batch_data, process_batch_qr, save_failure_report

# App configuration
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class QRCodeApp(ctk.CTk):
    """Main QR Code Generator Application"""
    
    # Default values (cached at class level for efficiency)
    DEFAULT_ERROR_CORRECTION = "Medium (15%)"
    DEFAULT_QR_COLOR = "#000000"
    DEFAULT_BG_COLOR = "#ffffff"
    DEFAULT_FORMAT = "PNG"
    QR_PREVIEW_SIZE = 200
    
    def __init__(self):
        super().__init__()
        self.title("Advanced QR Code Generator")
        self.geometry("700x650")
        
        # Initialize state
        self.logo_paths = {"tab1": None, "tab2": None, "tab3": None}
        self.generated_images = {"tab1": None, "tab3": None}
        self.image_refs = {"tab1": None, "tab3": None}  # Prevent GC
        self.batch_file_path = None
        
        debug_print("Initializing QRCodeApp")
        
        # Build UI
        self._build_ui()
        
        debug_print("App initialized")
    
    def _build_ui(self):
        """Build the main UI with tabs"""
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(expand=True, fill="both", padx=10, pady=10)
        
        self.tab1 = self.tabview.add("Single QR")
        self.tab2 = self.tabview.add("Batch QR")
        self.tab3 = self.tabview.add("VCard QR")
        
        self._build_single_qr_tab()
        self._build_batch_qr_tab()
        self._build_vcard_qr_tab()
    
    # ===== HELPER METHODS =====
    
    def _create_form_field(self, parent, row, label_text, entry_width=350, is_required=False):
        """Helper to create consistent form fields"""
        label = f"* {label_text}" if is_required else label_text
        ctk.CTkLabel(parent, text=label).grid(row=row, column=0, sticky="e", padx=5, pady=5)
        entry = ctk.CTkEntry(parent, width=entry_width)
        entry.grid(row=row, column=1, columnspan=2, padx=5, pady=5)
        return entry
    
    def _create_color_picker(self, parent, row, label_text, default_color):
        """Helper to create color picker fields"""
        ctk.CTkLabel(parent, text=label_text).grid(row=row, column=0, sticky="e", padx=5, pady=5)
        entry = ctk.CTkEntry(parent, width=100)
        entry.insert(0, default_color)
        entry.grid(row=row, column=1, sticky="w", padx=5, pady=5)
        return entry
    
    def _create_qr_options_section(self, parent, start_row, error_combo_ref, color_ref, bg_ref):
        """Create standard QR options (error correction, colors)"""
        ctk.CTkLabel(parent, text="Error Correction:").grid(row=start_row, column=0, sticky="e", padx=5, pady=5)
        error_combo = ctk.CTkComboBox(parent, values=list(ERROR_CORRECT_DICT.keys()), width=180)
        error_combo.set(self.DEFAULT_ERROR_CORRECTION)
        error_combo.grid(row=start_row, column=1, sticky="w", padx=5, pady=5)
        
        color_entry = self._create_color_picker(parent, start_row+1, "QR Color:", self.DEFAULT_QR_COLOR)
        bg_entry = self._create_color_picker(parent, start_row+2, "Background Color:", self.DEFAULT_BG_COLOR)
        
        return error_combo, color_entry, bg_entry
    
    def _select_logo(self, tab_key, label_widget):
        """Generic logo selection handler"""
        path = fd.askopenfilename(
            title=f"Select Logo for {tab_key}",
            filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp")]
        )
        if path:
            self.logo_paths[tab_key] = path
            label_widget.configure(text=os.path.basename(path))
            debug_print(f"Logo selected for {tab_key}: {path}")
        else:
            self.logo_paths[tab_key] = None
            label_widget.configure(text="No logo selected")
    
    def _display_qr_preview(self, img, canvas_widget, tab_key):
        """Display QR code preview (optimized)"""
        display_img = img.resize((self.QR_PREVIEW_SIZE, self.QR_PREVIEW_SIZE), Image.LANCZOS)
        img_tk = ImageTk.PhotoImage(display_img)
        canvas_widget.configure(image=img_tk, text="")
        self.image_refs[tab_key] = img_tk  # Prevent garbage collection
    
    # ===== SINGLE QR TAB =====
    
    def _build_single_qr_tab(self):
        """Build Single QR code tab"""
        frame = self.tab1
        
        # Form fields
        self.name_entry_tab1 = self._create_form_field(frame, 0, "Name (for filename):")
        self.link_entry_tab1 = self._create_form_field(frame, 1, "Link/Data:")
        
        # QR Options
        self.error_combo_tab1, self.color_entry_tab1, self.bg_entry_tab1 = \
            self._create_qr_options_section(frame, 2, None, None, None)
        
        # Logo selection
        self.logo_btn_tab1 = ctk.CTkButton(frame, text="Select Logo",
                                          command=lambda: self._select_logo("tab1", self.logo_label_tab1))
        self.logo_btn_tab1.grid(row=5, column=0, padx=5, pady=5)
        self.logo_label_tab1 = ctk.CTkLabel(frame, text="No logo selected", width=200, anchor="w")
        self.logo_label_tab1.grid(row=5, column=1, columnspan=2, sticky="w", padx=5, pady=5)
        
        # Output format
        ctk.CTkLabel(frame, text="Output Format:").grid(row=6, column=0, sticky="e", padx=5, pady=5)
        self.format_combo_tab1 = ctk.CTkComboBox(frame, values=list(SUPPORTED_FORMATS.keys()), width=100)
        self.format_combo_tab1.set(self.DEFAULT_FORMAT)
        self.format_combo_tab1.grid(row=6, column=1, sticky="w", padx=5, pady=5)
        
        # Action buttons
        buttons_frame = ctk.CTkFrame(frame)
        buttons_frame.grid(row=7, column=0, columnspan=3, pady=10)
        
        ctk.CTkButton(buttons_frame, text="Generate QR", command=self._generate_single_qr).pack(side="left", padx=5)
        ctk.CTkButton(buttons_frame, text="Clear Fields", command=self._clear_single_qr).pack(side="left", padx=5)
        self.save_btn_tab1 = ctk.CTkButton(buttons_frame, text="Save QR", 
                                           command=self._save_single_qr, state="disabled")
        self.save_btn_tab1.pack(side="left", padx=5)
        
        # QR Preview
        qr_frame = ctk.CTkFrame(frame, width=250, height=250)
        qr_frame.grid(row=8, column=0, columnspan=3, pady=10)
        qr_frame.grid_propagate(False)
        
        self.qr_canvas_tab1 = ctk.CTkLabel(qr_frame, text="QR Preview Area")
        self.qr_canvas_tab1.place(relx=0.5, rely=0.5, anchor="center")
    
    def _generate_single_qr(self):
        """Generate single QR code"""
        link = self.link_entry_tab1.get().strip()
        
        if not link:
            mb.showwarning("Input Error", "Please enter Link/Data for the QR code.")
            self.link_entry_tab1.focus()
            return
        
        try:
            self.qr_canvas_tab1.configure(text="Generating...")
            self.update_idletasks()
            
            # Generate QR
            error_correction = ERROR_CORRECT_DICT[self.error_combo_tab1.get()]
            img = generate_qr(
                link,
                error_correction,
                self.color_entry_tab1.get(),
                self.bg_entry_tab1.get(),
                self.logo_paths["tab1"]
            )
            
            self.generated_images["tab1"] = img
            self._display_qr_preview(img, self.qr_canvas_tab1, "tab1")
            self.save_btn_tab1.configure(state="normal")
            
            mb.showinfo("Success", "QR Code generated successfully.")
            
        except Exception as e:
            mb.showerror("Generation Error", f"Could not generate QR code: {e}")
            self.qr_canvas_tab1.configure(image=None, text="Error generating QR")
            self.image_refs["tab1"] = None
    
    def _clear_single_qr(self):
        """Clear all fields in single QR tab"""
        self.name_entry_tab1.delete(0, "end")
        self.link_entry_tab1.delete(0, "end")
        self.error_combo_tab1.set(self.DEFAULT_ERROR_CORRECTION)
        self.color_entry_tab1.delete(0, "end")
        self.color_entry_tab1.insert(0, self.DEFAULT_QR_COLOR)
        self.bg_entry_tab1.delete(0, "end")
        self.bg_entry_tab1.insert(0, self.DEFAULT_BG_COLOR)
        self.format_combo_tab1.set(self.DEFAULT_FORMAT)
        self.logo_paths["tab1"] = None
        self.logo_label_tab1.configure(text="No logo selected")
        self.qr_canvas_tab1.configure(image=None, text="QR Preview Area")
        self.image_refs["tab1"] = None
        self.generated_images["tab1"] = None
        self.save_btn_tab1.configure(state="disabled")
    
    def _save_single_qr(self):
        """Save single QR code"""
        if not self.generated_images["tab1"]:
            mb.showwarning("No QR Code", "Please generate a QR code first.")
            return
        
        name = self.name_entry_tab1.get().strip()
        format_key = self.format_combo_tab1.get()
        format_ext = SUPPORTED_FORMATS[format_key]
        
        initial_filename = f"{name}_qr{format_ext}" if name else f"qrcode{format_ext}"
        file_types = [(f"{k} files", f"*{v}") for k, v in SUPPORTED_FORMATS.items()]
        file_types.append(("All files", "*.*"))
        
        filepath = fd.asksaveasfilename(
            defaultextension=format_ext,
            initialfile=initial_filename,
            filetypes=file_types,
            title="Save QR Code As"
        )
        
        if filepath:
            try:
                # Ensure correct extension
                base, ext = os.path.splitext(filepath)
                if ext.lower() not in SUPPORTED_FORMATS.values():
                    filepath = base + format_ext
                
                save_qr_image(self.generated_images["tab1"], filepath, format_key)
                mb.showinfo("Saved", f"QR code saved as {filepath}")
            except Exception as e:
                mb.showerror("Save Error", f"Failed to save QR code: {e}")
    
    # ===== BATCH QR TAB =====
    
    def _build_batch_qr_tab(self):
        """Build Batch QR code tab"""
        frame = self.tab2
        
        # File selection
        file_frame = ctk.CTkFrame(frame)
        file_frame.pack(pady=10, padx=10, fill="x")
        
        ctk.CTkLabel(file_frame, text="CSV/Excel (Name, Link, Opt:LogoPath, Opt:OutFilename):").pack(side="left", padx=5)
        ctk.CTkButton(file_frame, text="Select File", command=self._select_batch_file).pack(side="left", padx=5)
        self.batch_file_label = ctk.CTkLabel(file_frame, text="No file selected", width=150, anchor="w")
        self.batch_file_label.pack(side="left", padx=5)
        
        # Options
        options_frame = ctk.CTkFrame(frame)
        options_frame.pack(pady=10, padx=10, fill="x", anchor="n")
        
        self.error_combo_tab2, self.color_entry_tab2, self.bg_entry_tab2 = \
            self._create_qr_options_section(options_frame, 0, None, None, None)
        
        # Logo selection
        ctk.CTkButton(options_frame, text="Select Default Logo",
                     command=lambda: self._select_logo("tab2", self.logo_label_tab2)).grid(row=3, column=0, padx=5, pady=5)
        self.logo_label_tab2 = ctk.CTkLabel(options_frame, text="No common logo selected", width=200, anchor="w")
        self.logo_label_tab2.grid(row=3, column=1, padx=5, pady=5, sticky="w")
        
        # Output format
        ctk.CTkLabel(options_frame, text="Output Format:").grid(row=4, column=0, sticky="e", padx=5, pady=5)
        self.format_combo_tab2 = ctk.CTkComboBox(options_frame, values=list(SUPPORTED_FORMATS.keys()), width=100)
        self.format_combo_tab2.set(self.DEFAULT_FORMAT)
        self.format_combo_tab2.grid(row=4, column=1, sticky="w", padx=5, pady=5)
        
        # Generate button
        self.batch_gen_btn = ctk.CTkButton(frame, text="Generate Batch QR Codes",
                                          command=self._generate_batch_qr, state="disabled")
        self.batch_gen_btn.pack(pady=20)
        
        # Progress bar
        self.batch_progress = ctk.CTkProgressBar(frame, width=400)
        self.batch_progress.set(0)
        self.batch_progress.pack_forget()
        
        # Status label
        self.batch_status_label = ctk.CTkLabel(frame, text="")
        self.batch_status_label.pack(pady=5)
    
    def _select_batch_file(self):
        """Select batch input file"""
        path = fd.askopenfilename(
            title="Select Batch Input File",
            filetypes=[("CSV/Excel files", "*.csv;*.xlsx;*.xls")]
        )
        if path:
            self.batch_file_path = path
            self.batch_file_label.configure(text=os.path.basename(path))
            self.batch_gen_btn.configure(state="normal")
            debug_print(f"Batch file selected: {path}")
        else:
            self.batch_file_path = None
            self.batch_file_label.configure(text="No file selected")
            self.batch_gen_btn.configure(state="disabled")
    
    def _generate_batch_qr(self):
        """Generate batch QR codes with validation"""
        if not self.batch_file_path:
            mb.showwarning("No file", "Please select a CSV or Excel file.")
            return
        
        out_dir = fd.askdirectory(title="Select Output Folder for Batch QR Codes")
        if not out_dir:
            return
        
        try:
            # Load data
            if self.batch_file_path.endswith(".csv"):
                df = pd.read_csv(self.batch_file_path, header=None, on_bad_lines='skip', dtype=str).fillna('')
            else:
                df = pd.read_excel(self.batch_file_path, header=None, dtype=str).fillna('')
            
            if df.empty or df.shape[1] < 2:
                mb.showerror("File Error", "File is empty or has insufficient columns.")
                return
            
            # Validate data
            debug_print("Validating batch data...")
            validation_report = validate_batch_data(df, self.logo_paths["tab2"])
            
            # Show validation summary
            if validation_report.has_errors():
                report_path = validation_report.save_to_file(out_dir)
                response = mb.askyesno(
                    "Validation Errors",
                    f"Found {len(validation_report.errors)} errors.\n\n"
                    f"Valid rows: {validation_report.valid_rows}/{validation_report.total_rows}\n\n"
                    f"Report saved to: {os.path.basename(report_path)}\n\n"
                    "Continue with valid rows only?"
                )
                if not response:
                    return
            elif validation_report.has_warnings():
                report_path = validation_report.save_to_file(out_dir)
                mb.showinfo(
                    "Validation Warnings",
                    f"Found warnings in data.\n\n"
                    f"Valid rows: {validation_report.valid_rows}/{validation_report.total_rows}\n\n"
                    f"Report saved to: {os.path.basename(report_path)}\n\n"
                    "Processing will continue..."
                )
            
            # Process batch
            self.batch_status_label.configure(text="Starting batch processing...")
            self.batch_progress.pack(pady=5)
            self.batch_progress.set(0)
            self.update_idletasks()
            
            error_correction = ERROR_CORRECT_DICT[self.error_combo_tab2.get()]
            fill_color = validate_hex_color(self.color_entry_tab2.get())
            back_color = validate_hex_color(self.bg_entry_tab2.get())
            
            def progress_callback(current, total, name):
                self.batch_progress.set(current / total)
                self.batch_status_label.configure(text=f"Processing {current}/{total}: {name}")
                self.update_idletasks()
            
            generated_count, failed_count, failed_items = process_batch_qr(
                df, out_dir, error_correction, fill_color, back_color,
                self.logo_paths["tab2"], self.format_combo_tab2.get(),
                progress_callback
            )
            
            # Save failure report if any
            if failed_items:
                failure_report_path = save_failure_report(failed_items, out_dir)
                failure_msg = f"\n\nFailure report saved to: {os.path.basename(failure_report_path)}"
            else:
                failure_msg = ""
            
            self.batch_progress.pack_forget()
            final_status = f"Complete: {generated_count} generated, {failed_count} failed"
            self.batch_status_label.configure(text=final_status)
            
            mb.showinfo("Batch Processing Done", f"{final_status}{failure_msg}")
            
        except Exception as e:
            mb.showerror("Batch Error", f"An error occurred: {e}")
            self.batch_status_label.configure(text=f"Error: {str(e)[:50]}...")
            self.batch_progress.pack_forget()
    
    # ===== VCARD QR TAB =====
    
    def _build_vcard_qr_tab(self):
        """Build VCard QR tab"""
        frame = self.tab3
        
        container = ctk.CTkScrollableFrame(frame)
        container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Personal Information
        ctk.CTkLabel(container, text="Personal Information",
                    font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, columnspan=3, sticky="w", padx=5, pady=(5,0))
        
        self.first_name_entry_tab3 = self._create_form_field(container, 1, "First Name:", is_required=True)
        self.last_name_entry_tab3 = self._create_form_field(container, 2, "Last Name:", is_required=True)
        
        # Contact Information
        ctk.CTkLabel(container, text="Contact Information",
                    font=ctk.CTkFont(size=14, weight="bold")).grid(row=3, column=0, columnspan=3, sticky="w", padx=5, pady=(15,0))
        
        self.phone_entry_tab3 = self._create_form_field(container, 4, "Phone Number:", is_required=True)
        self.email_entry_tab3 = self._create_form_field(container, 5, "Email Address:", is_required=True)
        self.website_entry_tab3 = self._create_form_field(container, 6, "Website:")
        
        # Professional Information
        ctk.CTkLabel(container, text="Professional Information",
                    font=ctk.CTkFont(size=14, weight="bold")).grid(row=7, column=0, columnspan=3, sticky="w", padx=5, pady=(15,0))
        
        self.company_entry_tab3 = self._create_form_field(container, 8, "Company Name:")
        self.job_title_entry_tab3 = self._create_form_field(container, 9, "Job Title:")
        
        # Address Information
        ctk.CTkLabel(container, text="Address Information",
                    font=ctk.CTkFont(size=14, weight="bold")).grid(row=10, column=0, columnspan=3, sticky="w", padx=5, pady=(15,0))
        
        self.street_entry_tab3 = self._create_form_field(container, 11, "Street Address:")
        self.city_entry_tab3 = self._create_form_field(container, 12, "City:")
        self.state_entry_tab3 = self._create_form_field(container, 13, "State/Province:")
        self.zip_entry_tab3 = self._create_form_field(container, 14, "ZIP/Postal Code:")
        self.country_entry_tab3 = self._create_form_field(container, 15, "Country:")
        
        # QR Code Options
        ctk.CTkLabel(container, text="QR Code Options",
                    font=ctk.CTkFont(size=14, weight="bold")).grid(row=16, column=0, columnspan=3, sticky="w", padx=5, pady=(15,0))
        
        self.error_combo_tab3, self.color_entry_tab3, self.bg_entry_tab3 = \
            self._create_qr_options_section(container, 17, None, None, None)
        
        # Logo selection
        ctk.CTkButton(container, text="Select Logo",
                     command=lambda: self._select_logo("tab3", self.logo_label_tab3)).grid(row=20, column=0, padx=5, pady=5)
        self.logo_label_tab3 = ctk.CTkLabel(container, text="No logo selected", width=200, anchor="w")
        self.logo_label_tab3.grid(row=20, column=1, columnspan=2, sticky="w", padx=5, pady=5)
        
        # Output format
        ctk.CTkLabel(container, text="Output Format:").grid(row=21, column=0, sticky="e", padx=5, pady=5)
        self.format_combo_tab3 = ctk.CTkComboBox(container, values=list(SUPPORTED_FORMATS.keys()), width=100)
        self.format_combo_tab3.set(self.DEFAULT_FORMAT)
        self.format_combo_tab3.grid(row=21, column=1, sticky="w", padx=5, pady=5)
        
        # Required fields note
        ctk.CTkLabel(container, text="* Required fields",
                    font=ctk.CTkFont(size=11, slant="italic")).grid(row=22, column=0, columnspan=3, sticky="w", padx=5, pady=(10,5))
        
        # Action buttons
        buttons_frame = ctk.CTkFrame(container)
        buttons_frame.grid(row=23, column=0, columnspan=3, pady=10)
        
        ctk.CTkButton(buttons_frame, text="Generate VCard QR", command=self._generate_vcard_qr).pack(side="left", padx=5)
        ctk.CTkButton(buttons_frame, text="Clear Fields", command=self._clear_vcard_qr).pack(side="left", padx=5)
        
        # QR Display Area
        display_frame = ctk.CTkFrame(frame)
        display_frame.pack(fill="x", padx=10, pady=10)
        
        qr_frame = ctk.CTkFrame(display_frame, width=250, height=250)
        qr_frame.pack(pady=10)
        qr_frame.grid_propagate(False)
        
        self.qr_canvas_tab3 = ctk.CTkLabel(qr_frame, text="VCard QR Preview Area")
        self.qr_canvas_tab3.place(relx=0.5, rely=0.5, anchor="center")
        
        self.save_btn_tab3 = ctk.CTkButton(display_frame, text="Save VCard QR",
                                           command=self._save_vcard_qr, state="disabled")
        self.save_btn_tab3.pack(pady=5)
    
    def _generate_vcard_qr(self):
        """Generate VCard QR code"""
        # Get all fields
        first_name = self.first_name_entry_tab3.get().strip()
        last_name = self.last_name_entry_tab3.get().strip()
        phone = self.phone_entry_tab3.get().strip()
        email = self.email_entry_tab3.get().strip()
        
        # Validate required fields
        if not first_name or not last_name:
            mb.showwarning("Input Error", "Please enter First Name and Last Name.")
            (self.first_name_entry_tab3 if not first_name else self.last_name_entry_tab3).focus()
            return
        
        if not phone and not email:
            mb.showwarning("Input Error", "Please provide at least Phone or Email.")
            self.phone_entry_tab3.focus()
            return
        
        try:
            self.qr_canvas_tab3.configure(text="Generating...")
            self.update_idletasks()
            
            # Build VCard
            vcard_data = build_vcard(
                first_name, last_name, phone, email,
                self.website_entry_tab3.get().strip(),
                self.company_entry_tab3.get().strip(),
                self.job_title_entry_tab3.get().strip(),
                self.street_entry_tab3.get().strip(),
                self.city_entry_tab3.get().strip(),
                self.state_entry_tab3.get().strip(),
                self.zip_entry_tab3.get().strip(),
                self.country_entry_tab3.get().strip()
            )
            
            debug_print(f"Generated VCard:\n{vcard_data}")
            
            # Generate QR
            error_correction = ERROR_CORRECT_DICT[self.error_combo_tab3.get()]
            img = generate_qr(
                vcard_data,
                error_correction,
                self.color_entry_tab3.get(),
                self.bg_entry_tab3.get(),
                self.logo_paths["tab3"]
            )
            
            self.generated_images["tab3"] = img
            self._display_qr_preview(img, self.qr_canvas_tab3, "tab3")
            self.save_btn_tab3.configure(state="normal")
            
            mb.showinfo("Success", "VCard QR Code generated successfully.")
            
        except Exception as e:
            mb.showerror("Generation Error", f"Could not generate VCard QR code: {e}")
            self.qr_canvas_tab3.configure(image=None, text="Error generating QR")
            self.image_refs["tab3"] = None
    
    def _clear_vcard_qr(self):
        """Clear all VCard fields"""
        entries = [
            self.first_name_entry_tab3, self.last_name_entry_tab3,
            self.phone_entry_tab3, self.email_entry_tab3, self.website_entry_tab3,
            self.company_entry_tab3, self.job_title_entry_tab3,
            self.street_entry_tab3, self.city_entry_tab3, self.state_entry_tab3,
            self.zip_entry_tab3, self.country_entry_tab3
        ]
        for entry in entries:
            entry.delete(0, "end")
        
        self.error_combo_tab3.set(self.DEFAULT_ERROR_CORRECTION)
        self.color_entry_tab3.delete(0, "end")
        self.color_entry_tab3.insert(0, self.DEFAULT_QR_COLOR)
        self.bg_entry_tab3.delete(0, "end")
        self.bg_entry_tab3.insert(0, self.DEFAULT_BG_COLOR)
        self.format_combo_tab3.set(self.DEFAULT_FORMAT)
        self.logo_paths["tab3"] = None
        self.logo_label_tab3.configure(text="No logo selected")
        self.qr_canvas_tab3.configure(image=None, text="VCard QR Preview Area")
        self.image_refs["tab3"] = None
        self.generated_images["tab3"] = None
        self.save_btn_tab3.configure(state="disabled")
    
    def _save_vcard_qr(self):
        """Save VCard QR code"""
        if not self.generated_images["tab3"]:
            mb.showwarning("No QR Code", "Please generate a VCard QR code first.")
            return
        
        first_name = self.first_name_entry_tab3.get().strip()
        last_name = self.last_name_entry_tab3.get().strip()
        format_key = self.format_combo_tab3.get()
        format_ext = SUPPORTED_FORMATS[format_key]
        
        initial_filename = f"{first_name}_{last_name}_vcard{format_ext}" if first_name and last_name else f"vcard_qr{format_ext}"
        file_types = [(f"{k} files", f"*{v}") for k, v in SUPPORTED_FORMATS.items()]
        file_types.append(("All files", "*.*"))
        
        filepath = fd.asksaveasfilename(
            defaultextension=format_ext,
            initialfile=initial_filename,
            filetypes=file_types,
            title="Save VCard QR Code As"
        )
        
        if filepath:
            try:
                base, ext = os.path.splitext(filepath)
                if ext.lower() not in SUPPORTED_FORMATS.values():
                    filepath = base + format_ext
                
                save_qr_image(self.generated_images["tab3"], filepath, format_key)
                mb.showinfo("Saved", f"VCard QR code saved as {filepath}")
            except Exception as e:
                mb.showerror("Save Error", f"Failed to save VCard QR code: {e}")


if __name__ == "__main__":
    app = QRCodeApp()
    app.mainloop()
