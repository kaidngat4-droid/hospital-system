// ════════════════════════════════════════════
// Hospital Management System - Main JS
// ════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', function() {
    
    // ─── Sidebar Toggle ───
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', function() {
            sidebar.classList.toggle('collapsed');
            localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
        });
    }
    
    // استعادة حالة الـ sidebar
    if (localStorage.getItem('sidebarCollapsed') === 'true' && sidebar) {
        sidebar.classList.add('collapsed');
    }
    
    // ─── Auto-dismiss alerts after 5 seconds ───
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.5s ease';
            setTimeout(function() { alert.remove(); }, 500);
        }, 5000);
    });
    
    // ─── Form validation enhancement ───
    const forms = document.querySelectorAll('form');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(e) {
            const requiredFields = form.querySelectorAll('[required]');
            let valid = true;
            
            requiredFields.forEach(function(field) {
                if (!field.value.trim()) {
                    valid = false;
                    field.style.borderColor = '#e53935';
                    field.style.boxShadow = '0 0 0 4px rgba(229, 57, 53, 0.1)';
                } else {
                    field.style.borderColor = '';
                    field.style.boxShadow = '';
                }
            });
            
            if (!valid) {
                e.preventDefault();
            }
        });
    });
    
    // ─── Search input animation ───
    const searchInputs = document.querySelectorAll('input[name="search"]');
    searchInputs.forEach(function(input) {
        input.addEventListener('focus', function() {
            this.style.transform = 'scale(1.02)';
            this.style.transition = 'transform 0.3s ease';
        });
        input.addEventListener('blur', function() {
            this.style.transform = '';
        });
    });
    
    // ─── Table row hover effect ───
    const tableRows = document.querySelectorAll('tbody tr');
    tableRows.forEach(function(row) {
        row.addEventListener('mouseenter', function() {
            this.style.transform = 'translateX(-4px)';
            this.style.transition = 'transform 0.2s ease';
        });
        row.addEventListener('mouseleave', function() {
            this.style.transform = '';
        });
    });
    
    // ─── Confirm delete actions ───
    const deleteButtons = document.querySelectorAll('[data-confirm]');
    deleteButtons.forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            const message = this.getAttribute('data-confirm') || 'هل أنت متأكد؟';
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
    
    // ─── Date input - set default to today ───
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(function(input) {
        if (!input.value && !input.hasAttribute('data-no-default')) {
            const today = new Date().toISOString().split('T')[0];
            input.value = today;
        }
    });
    
    // ─── Time input - set default to current time ───
    const timeInputs = document.querySelectorAll('input[type="time"]');
    timeInputs.forEach(function(input) {
        if (!input.value) {
            const now = new Date();
            const hours = String(now.getHours()).padStart(2, '0');
            const minutes = String(now.getMinutes()).padStart(2, '0');
            input.value = hours + ':' + minutes;
        }
    });
    
    // ─── Loading state for submit buttons ───
    const submitButtons = document.querySelectorAll('button[type="submit"]');
    submitButtons.forEach(function(btn) {
        btn.addEventListener('click', function() {
            if (this.form && this.form.checkValidity()) {
                const originalText = this.innerHTML;
                this.disabled = true;
                this.innerHTML = '⏳ جاري المعالجة...';
                this.style.opacity = '0.7';
                
                // استعادة بعد 10 ثواني كحد أقصى
                setTimeout(function() {
                    this.disabled = false;
                    this.innerHTML = originalText;
                    this.style.opacity = '1';
                }.bind(this), 10000);
            }
        });
    });
    
    // ─── Keyboard shortcuts ───
    document.addEventListener('keydown', function(e) {
        // Escape لإغلاق النماذج المنسدلة
        if (e.key === 'Escape') {
            const visibleForms = document.querySelectorAll('[id$="Form"]');
            visibleForms.forEach(function(form) {
                if (form.style.display !== 'none' && form.style.display !== '') {
                    form.style.display = 'none';
                }
            });
        }
    });
    
    // ─── Intersection Observer للحركات ───
    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(function(entry) {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, { threshold: 0.1 });
    
    document.querySelectorAll('.card, .stat-card').forEach(function(el) {
        el.style.opacity = '0';
        el.style.transform = 'translateY(20px)';
        el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
        observer.observe(el);
    });
    
    console.log('🏥 Hospital Management System - Ready');
});

// ─── Global Functions ───

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    if (sidebar) {
        sidebar.classList.toggle('collapsed');
        localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
    }
}

function confirmAction(message) {
    return confirm(message || 'هل أنت متأكد من هذا الإجراء؟');
}
