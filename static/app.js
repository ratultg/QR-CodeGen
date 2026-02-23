// QR Code Generator - Client-side JavaScript

// Tab switching
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const tabName = btn.dataset.tab;
        
        // Update active tab button
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        
        // Update active tab content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(`${tabName}-tab`).classList.add('active');
    });
});

// Helper functions
function showLoading() {
    document.getElementById('loading-overlay').style.display = 'flex';
}

function hideLoading() {
    document.getElementById('loading-overlay').style.display = 'none';
}

function showError(message) {
    alert(`Error: ${message}`);
}

function showSuccess(message) {
    alert(message);
}

// Single QR Code Generation
document.getElementById('generate-single-btn').addEventListener('click', async () => {
    const data = document.getElementById('single-data').value.trim();
    
    if (!data) {
        showError('Please enter data or URL');
        return;
    }
    
    showLoading();
    
    try {
        const formData = new FormData();
        formData.append('data', data);
        formData.append('color', document.getElementById('single-color').value);
        formData.append('bg_color', document.getElementById('single-bg-color').value);
        formData.append('error_correction', document.getElementById('single-error').value);
        formData.append('size', document.getElementById('single-size').value);
        
        // Add logo if selected
        const logoFile = document.getElementById('single-logo').files[0];
        if (logoFile) {
            formData.append('logo', logoFile);
        }
        
        const response = await fetch('/api/generate_single', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            document.getElementById('single-preview-img').src = result.image;
            document.getElementById('single-preview').style.display = 'block';
        } else {
            showError(result.error);
        }
    } catch (error) {
        showError('Failed to generate QR code: ' + error.message);
    } finally {
        hideLoading();
    }
});

// Download single QR code
document.getElementById('download-single-btn').addEventListener('click', () => {
    const img = document.getElementById('single-preview-img');
    const link = document.createElement('a');
    link.download = 'qr_code.png';
    link.href = img.src;
    link.click();
});

// VCard QR Code Generation
document.getElementById('generate-vcard-btn').addEventListener('click', async () => {
    const fullName = document.getElementById('vcard-name').value.trim();
    
    if (!fullName) {
        showError('Full name is required');
        return;
    }
    
    showLoading();
    
    try {
        const response = await fetch('/api/generate_vcard', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                full_name: fullName,
                organization: document.getElementById('vcard-org').value,
                title: document.getElementById('vcard-title').value,
                phone: document.getElementById('vcard-phone').value,
                email: document.getElementById('vcard-email').value,
                website: document.getElementById('vcard-website').value,
                address: document.getElementById('vcard-address').value,
                note: document.getElementById('vcard-note').value,
                color: document.getElementById('vcard-color').value,
                bg_color: document.getElementById('vcard-bg-color').value,
                error_correction: document.getElementById('vcard-error').value,
                size: document.getElementById('vcard-size').value
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            document.getElementById('vcard-preview-img').src = result.image;
            document.getElementById('vcard-preview').style.display = 'block';
        } else {
            showError(result.error);
        }
    } catch (error) {
        showError('Failed to generate VCard QR: ' + error.message);
    } finally {
        hideLoading();
    }
});

// Download VCard QR code
document.getElementById('download-vcard-btn').addEventListener('click', () => {
    const img = document.getElementById('vcard-preview-img');
    const name = document.getElementById('vcard-name').value.trim().replace(/[^a-zA-Z0-9]/g, '_');
    const link = document.createElement('a');
    link.download = `vcard_${name}.png`;
    link.href = img.src;
    link.click();
});

// Batch QR Code - Table Management
let rowIdCounter = 1;

function addTableRow(name = '', link = '', logo = '') {
    const tbody = document.getElementById('batch-table-body');
    const row = tbody.insertRow();
    const rowId = rowIdCounter++;
    
    row.setAttribute('data-row-id', rowId);
    row.innerHTML = `
        <td contenteditable="true" class="editable">${name}</td>
        <td contenteditable="true" class="editable">${link}</td>
        <td class="logo-cell">
            <input type="file" class="logo-input" accept="image/*" style="display: none;" data-row-id="${rowId}">
            <label class="logo-btn" title="Upload logo for this row">
                🖼️
                <input type="file" class="logo-input-hidden" accept="image/*" style="display: none;">
            </label>
            <span class="logo-status"></span>
        </td>
        <td><button class="delete-row-btn" title="Delete row">✕</button></td>
    `;
    
    // Add logo upload handler
    const fileInput = row.querySelector('.logo-input');
    const logoBtn = row.querySelector('.logo-btn');
    const statusSpan = row.querySelector('.logo-status');
    
    logoBtn.addEventListener('click', () => {
        fileInput.click();
    });
    
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            statusSpan.textContent = '✓';
            statusSpan.className = 'logo-status active';
            logoBtn.classList.add('has-logo');
        } else {
            statusSpan.textContent = '';
            statusSpan.className = 'logo-status';
            logoBtn.classList.remove('has-logo');
        }
    });
    
    // Add delete handler
    row.querySelector('.delete-row-btn').addEventListener('click', () => {
        if (tbody.rows.length > 1) {
            row.remove();
        } else {
            showError('Cannot delete the last row');
        }
    });
}

document.getElementById('add-row-btn').addEventListener('click', () => {
    addTableRow();
});

// Initialize first row handlers
(function initFirstRow() {
    const firstRow = document.querySelector('#batch-table-body tr');
    const fileInput = firstRow.querySelector('.logo-input');
    const logoBtn = firstRow.querySelector('.logo-btn');
    const statusSpan = firstRow.querySelector('.logo-status');
    
    logoBtn.addEventListener('click', () => {
        fileInput.click();
    });
    
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            statusSpan.textContent = '✓';
            statusSpan.className = 'logo-status active';
            logoBtn.classList.add('has-logo');
        } else {
            statusSpan.textContent = '';
            statusSpan.className = 'logo-status';
            logoBtn.classList.remove('has-logo');
        }
    });
    
    firstRow.querySelector('.delete-row-btn').addEventListener('click', function() {
        const tbody = document.getElementById('batch-table-body');
        if (tbody.rows.length > 1) {
            this.closest('tr').remove();
        } else {
            showError('Cannot delete the last row');
        }
    });
})();

// Clear all rows
document.getElementById('clear-table-btn').addEventListener('click', () => {
    if (confirm('Clear all rows?')) {
        const tbody = document.getElementById('batch-table-body');
        tbody.innerHTML = '';
        addTableRow();
    }
});

// Paste from Excel/Clipboard
document.getElementById('batch-table-body').addEventListener('paste', (e) => {
    e.preventDefault();
    
    const text = e.clipboardData.getData('text/plain');
    const rows = text.split('\n').filter(row => row.trim());
    
    if (rows.length === 0) return;
    
    const currentCell = e.target;
    const currentRow = currentCell.closest('tr');
    const tbody = document.getElementById('batch-table-body');
    
    // Parse pasted data (only name and link, ignore logo path)
    const data = rows.map(row => {
        const cells = row.split('\t');
        return {
            name: cells[0] || '',
            link: cells[1] || ''
        };
    });
    
    // Clear existing rows if pasting multiple
    if (data.length > 1) {
        tbody.innerHTML = '';
    }
    
    // Add rows
    data.forEach(rowData => {
        addTableRow(rowData.name, rowData.link);
    });
});

// Template download dropdown
document.getElementById('download-template-btn').addEventListener('click', (e) => {
    e.stopPropagation();
    const dropdown = e.target.nextElementSibling;
    dropdown.style.display = dropdown.style.display === 'block' ? 'none' : 'block';
});

// Close dropdown when clicking outside
document.addEventListener('click', () => {
    const dropdowns = document.querySelectorAll('.dropdown-menu');
    dropdowns.forEach(d => d.style.display = 'none');
});

// Default logo indicator
document.getElementById('batch-default-logo').addEventListener('change', (e) => {
    const indicator = document.getElementById('default-logo-name');
    if (e.target.files.length > 0) {
        indicator.textContent = '✓ Logo selected';
        indicator.style.display = 'inline';
    } else {
        indicator.textContent = '';
        indicator.style.display = 'none';
    }
});

// Upload CSV/Excel
document.getElementById('upload-csv-btn').addEventListener('click', () => {
    document.getElementById('csv-file-input').click();
});

document.getElementById('csv-file-input').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    showLoading();
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/api/upload_csv', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            const tbody = document.getElementById('batch-table-body');
            tbody.innerHTML = '';
            
            result.rows.forEach(row => {
                addTableRow(
                    row.name || '',
                    row.link || ''
                );
            });
            
            showSuccess(`Loaded ${result.rows.length} rows`);
        } else {
            showError(result.error);
        }
    } catch (error) {
        showError('Failed to upload file: ' + error.message);
    } finally {
        hideLoading();
        e.target.value = ''; // Reset input
    }
});

// Get table data as array
function getTableData() {
    const tbody = document.getElementById('batch-table-body');
    const rows = [];
    
    for (let i = 0; i < tbody.rows.length; i++) {
        const row = tbody.rows[i];
        const cells = row.querySelectorAll('.editable');
        const rowId = row.getAttribute('data-row-id');
        
        rows.push({
            rowId: rowId,
            name: cells[0].textContent.trim(),
            link: cells[1].textContent.trim()
        });
    }
    
    return rows;
}

// Get logo files from table
function getLogoFiles() {
    const tbody = document.getElementById('batch-table-body');
    const logoFiles = {};
    
    for (let i = 0; i < tbody.rows.length; i++) {
        const row = tbody.rows[i];
        const rowId = row.getAttribute('data-row-id');
        const fileInput = row.querySelector('.logo-input');
        
        if (fileInput.files.length > 0) {
            logoFiles[rowId] = fileInput.files[0];
        }
    }
    
    return logoFiles;
}

// Validate batch data
document.getElementById('validate-batch-btn').addEventListener('click', async () => {
    const rows = getTableData();
    
    if (rows.length === 0 || (rows.length === 1 && !rows[0].name && !rows[0].link)) {
        showError('No data to validate');
        return;
    }
    
    showLoading();
    
    try {
        const response = await fetch('/api/validate_batch', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ rows })
        });
        
        const result = await response.json();
        
        if (result.success) {
            displayValidationReport(result.report);
        } else {
            showError(result.error);
        }
    } catch (error) {
        showError('Validation failed: ' + error.message);
    } finally {
        hideLoading();
    }
});

// Display validation report
function displayValidationReport(report) {
    const reportDiv = document.getElementById('validation-report');
    
    let html = '<h3>Validation Report</h3>';
    html += `<div class="report-stats">`;
    html += `<p><strong>Total Rows:</strong> ${report.total_rows}</p>`;
    html += `<p><strong>Valid Rows:</strong> ${report.valid_rows}</p>`;
    html += `<p><strong>Errors:</strong> <span class="error-count">${report.error_count}</span></p>`;
    html += `<p><strong>Warnings:</strong> <span class="warning-count">${report.warning_count}</span></p>`;
    html += `</div>`;
    
    if (report.errors.length > 0) {
        html += '<div class="report-errors"><h4>Errors:</h4><ul>';
        report.errors.forEach(error => {
            html += `<li class="error-item">${error}</li>`;
        });
        html += '</ul></div>';
    }
    
    if (report.warnings.length > 0) {
        html += '<div class="report-warnings"><h4>Warnings:</h4><ul>';
        report.warnings.forEach(warning => {
            html += `<li class="warning-item">${warning}</li>`;
        });
        html += '</ul></div>';
    }
    
    if (report.error_count === 0 && report.warning_count === 0) {
        html += '<p class="success-message">✓ All data is valid!</p>';
    }
    
    reportDiv.innerHTML = html;
    reportDiv.style.display = 'block';
}

// Generate batch QR codes
document.getElementById('generate-batch-btn').addEventListener('click', async () => {
    const rows = getTableData();
    
    if (rows.length === 0 || (rows.length === 1 && !rows[0].name && !rows[0].link)) {
        showError('No data to process');
        return;
    }
    
    // Filter out empty rows
    const validRows = rows.filter(row => row.name && row.link);
    
    if (validRows.length === 0) {
        showError('No valid rows found. Each row must have a name and link.');
        return;
    }
    
    if (!confirm(`Generate ${validRows.length} QR codes?`)) {
        return;
    }
    
    showLoading();
    
    try {
        const formData = new FormData();
        formData.append('rows', JSON.stringify(validRows));
        formData.append('options', JSON.stringify({
            color: document.getElementById('batch-color').value,
            bg_color: document.getElementById('batch-bg-color').value,
            error_correction: document.getElementById('batch-error').value,
            format: document.getElementById('batch-format').value,
            size: document.getElementById('batch-size').value
        }));
        
        // Add default logo if selected
        const logoFile = document.getElementById('batch-default-logo').files[0];
        if (logoFile) {
            formData.append('default_logo', logoFile);
        }
        
        // Add individual logo files
        const logoFiles = getLogoFiles();
        for (const [rowId, file] of Object.entries(logoFiles)) {
            formData.append(`logo_${rowId}`, file);
        }
        
        const response = await fetch('/api/generate_batch', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            const statusDiv = document.getElementById('batch-status');
            statusDiv.innerHTML = `
                <h3>Generation Complete</h3>
                <p><strong>Successful:</strong> ${result.successful}</p>
                <p><strong>Failed:</strong> ${result.failed}</p>
                <a href="${result.download_url}" class="btn btn-primary" download>Download ZIP</a>
            `;
            statusDiv.style.display = 'block';
            
            // Trigger download automatically
            window.location.href = result.download_url;
        } else {
            showError(result.error);
        }
    } catch (error) {
        showError('Generation failed: ' + error.message);
    } finally {
        hideLoading();
    }
});
