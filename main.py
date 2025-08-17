# احفظ هذا الملف باسم main.py

import os
import json
from flask import Flask, Response, request, jsonify, render_template_string
from flask_sqlalchemy import SQLAlchemy

# --- 1. إعداد التطبيق وقاعدة البيانات ---
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///permits.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)


# --- 2. تعريف جداول قاعدة البيانات ---
class Template(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key_name = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)

class Permit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    template_key = db.Column(db.String(50), nullable=False)
    data = db.Column(db.Text, nullable=False) # بيانات الحقول كـ JSON
    content_editor = db.Column(db.Text, nullable=True)
    signature = db.Column(db.Text, nullable=True) # Base64
    stamp = db.Column(db.Text, nullable=True) # Base64
    font_family = db.Column(db.String(50), default="'Amiri', serif")
    font_size = db.Column(db.String(10), default="19")
    font_color = db.Column(db.String(10), default="#000000")


# --- 3. تضمين الواجهة (HTML, CSS, JS) داخل متغيرات نصية ---

CSS_STYLES = """
:root {
    --primary-bg: #f0f2f5; --secondary-bg: #ffffff; --sidebar-bg: #2c3e50;
    --header-bg: #34495e; --primary-text: #333333; --secondary-text: #ecf0f1;
    --accent-color: #3498db; --border-color: #dfe4e8;
    --shadow: 0 4px 12px rgba(0, 0, 0, 0.08); --sidebar-width-desktop: 420px;
    --preview-font-size: 19px; --preview-font-color: #000000;
}
.dark-mode {
    --primary-bg: #1a1a2e; --secondary-bg: #24243e; --sidebar-bg: #1f1f34;
    --header-bg: #2a2a4a; --primary-text: #e0e0e0; --secondary-text: #e0e0e0;
    --accent-color: #5d9cec; --border-color: #444466; --preview-font-color: #f0f0f0;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
    font-family: 'Tajawal', sans-serif; background-color: var(--primary-bg); color: var(--primary-text);
    display: flex; transition: background-color 0.3s, color 0.3s;
    min-height: 100vh; overflow-x: hidden;
}
#sidebar {
    width: 90%; max-width: 420px; height: 100vh; background-color: var(--sidebar-bg);
    color: var(--secondary-text); display: flex; flex-direction: column;
    position: fixed; right: 0; top: 0; box-shadow: -5px 0 15px rgba(0,0,0,0.2);
    z-index: 1000; transform: translateX(100%); transition: transform 0.3s ease-in-out;
    overflow-y: auto;
}
#sidebar.visible { transform: translateX(0); }
.sidebar-header {
    padding: 20px; text-align: center; background-color: var(--header-bg);
    position: sticky; top: 0; z-index: 10;
}
.sidebar-header h2 { font-size: 1.6rem; }
.sidebar-content { flex-grow: 1; padding: 15px; }
.control-section {
    background-color: rgba(255,255,255,0.05); border-radius: 8px; margin-bottom: 20px;
    padding: 15px; border: 1px solid rgba(255,255,255,0.1);
}
.control-section-header {
    font-size: 1.2rem; font-weight: 600; margin-bottom: 15px;
    padding-bottom: 10px; border-bottom: 1px solid rgba(255,255,255,0.2);
}
details > summary {
    font-size: 1.2rem; font-weight: 600; cursor: pointer; list-style: none;
    padding: 10px; border-radius: 5px; margin-bottom: 10px;
    background-color: rgba(0,0,0,0.2); transition: background-color 0.2s;
}
details > summary::-webkit-details-marker { display: none; }
details[open] > summary { background-color: var(--accent-color); }
.input-group { margin-bottom: 15px; }
label { display: block; margin-bottom: 8px; font-size: 1rem; }
input, select, textarea {
    width: 100%; padding: 14px; border-radius: 5px; border: 1px solid var(--border-color);
    background-color: var(--primary-bg); color: var(--primary-text);
    font-size: 1.1rem; font-family: 'Tajawal', sans-serif;
}
textarea { resize: vertical; min-height: 120px; }
.signature-pad { background-color: white; border: 2px dashed var(--border-color); cursor: crosshair; }
#signature-canvas { display: block; width: 100%; height: 150px; }
.signature-controls { display: flex; gap: 10px; margin-bottom: 15px; flex-wrap: wrap; }
.signature-controls .color-btn, .signature-controls .size-btn {
    border: 2px solid #fff; transition: transform 0.2s; cursor: pointer;
    padding: 8px; border-radius: 5px;
}
.signature-controls .color-btn { width: 40px; height: 40px; border-radius: 50%; }
.signature-controls .active { transform: scale(1.2); box-shadow: 0 0 0 3px var(--accent-color); }
.signature-buttons { display: flex; gap: 10px; margin-top: 10px; }
.btn {
    display: flex; align-items: center; justify-content: center;
    width: 100%; padding: 15px; border: none; border-radius: 8px;
    font-size: 1.1rem; font-weight: 600; cursor: pointer; transition: all 0.3s;
    gap: 10px; margin-bottom: 10px;
}
.btn:active { transform: scale(0.98); }
.btn-primary { background-color: var(--accent-color); color: white; }
.btn-secondary { background-color: #6c757d; color: white; }
.btn-success { background-color: #28a745; color: white; }
.btn-warning { background-color: #f39c12; color: white; }
#main-content { width: 100%; padding: 15px; transition: margin-right 0.3s ease-in-out; }
.toolbar {
    width: 100%; background-color: var(--secondary-bg); padding: 15px;
    border-radius: 12px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; gap: 15px; margin-bottom: 20px;
}
.toolbar-group { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; width: 100%; justify-content: center; }
.toolbar .btn { width: auto; padding: 10px 15px; }
#permit-wrapper { max-width: 840px; margin: 0 auto; }
.permit-preview {
    background: white; color: var(--preview-font-color);
    border: 2px double #000; padding: 30px;
    box-shadow: 0 0 20px rgba(0,0,0,0.2);
    font-family: 'Amiri', serif;
    font-size: var(--preview-font-size);
    position: relative;
    width: 100%;
    aspect-ratio: 210 / 297; /* A4 Ratio */
    display: flex; flex-direction: column;
}
.permit-header { text-align: center; margin-bottom: 30px; }
.permit-header h1 { font-size: 1.4em; font-weight: bold; margin-bottom: 15px; }
.permit-header h2 { font-size: 1.3em; font-weight: bold; padding: 5px 20px; border-bottom: 3px double #000; display: inline-block; }
.permit-content { line-height: 2.5; white-space: pre-wrap; flex-grow: 1; }
.optional-data { margin-top: 25px; padding-top: 15px; border-top: 1px dashed #ccc; font-size: 0.9em; }
.permit-footer {
    margin-top: auto; padding-top: 20px;
    display: flex; justify-content: space-between; align-items: flex-end; width: 100%; gap: 20px;
}
.footer-section { text-align: center; flex: 1; min-width: 150px; }
.footer-section p { font-weight: bold; margin-bottom: 10px; font-size: 0.9em; }
#signature-preview-img { max-height: 90px; max-width: 200px; }
.serial-container { font-weight: bold; padding: 5px; border: 1px solid #ccc; background: #f9f9f9; margin: 0 auto; color: #000; }
#stamp-preview-img { max-width: 130px; max-height: 130px; display: none; }
.serial-number { position: absolute; top: 15px; left: 15px; font-size: 0.7em; font-family: 'Courier New', monospace; }
.history-list { list-style: none; width: 100%; }
.history-item {
    padding: 12px; border-radius: 8px; margin-bottom: 10px;
    background-color: rgba(0,0,0,0.2); transition: background-color 0.2s;
}
.history-item-header { display: flex; justify-content: space-between; align-items: center; }
.history-item-info { cursor: pointer; flex-grow: 1; }
.history-item-actions { display: flex; gap: 10px; }
.history-btn { background: none; border: none; color: white; font-size: 1.1rem; cursor: pointer; padding: 5px; border-radius: 5px; transition: background-color 0.2s; }
.history-btn:hover { background-color: rgba(255,255,255,0.2); }
.history-btn.delete { color: #e74c3c; }
#editor-modal {
    position: fixed; top: 0; left: 0; width: 100%; height: 100%;
    background-color: rgba(0,0,0,0.8); z-index: 2000;
    display: none; flex-direction: column; padding: 15px;
}
#editor-modal.visible { display: flex; }
#modal-textarea { width: 100%; flex-grow: 1; font-size: 1.2rem; padding: 15px; margin-bottom: 15px; }
.sidebar-overlay {
    position: fixed; top: 0; left: 0; right: 0; bottom: 0;
    background-color: rgba(0,0,0,0.5); z-index: 999;
    opacity: 0; visibility: hidden; transition: opacity 0.3s, visibility 0.3s;
}
.sidebar-overlay.visible { opacity: 1; visibility: visible; }
@media (min-width: 992px) {
    #sidebar { width: var(--sidebar-width-desktop); transform: translateX(0); }
    #main-content { margin-right: var(--sidebar-width-desktop); }
    #toggle-sidebar-btn { display: none; }
    .sidebar-overlay { display: none; }
    .toolbar { flex-direction: row; justify-content: space-between; }
    .toolbar-group { width: auto; }
}
@media print {
    body { background: none; }
    #sidebar, .toolbar, .sidebar-overlay, #editor-modal { display: none !important; }
    #main-content { margin: 0 !important; width: 100%; padding: 0; }
    #permit-wrapper { max-width: 100%; }
    .permit-preview { box-shadow: none; border: 1px solid #000; page-break-after: always; height: 100vh !important; }
}
"""

JS_SCRIPT = """
document.addEventListener('DOMContentLoaded', function() {
    const DOM = Object.fromEntries(
        [...document.querySelectorAll('[id]')].map(el => [ el.id.replace(/-(\\w)/g, (_, c) => c.toUpperCase()), el ])
    );
    DOM.body = document.body;
    DOM.permitPreview = document.querySelector('.permit-preview');

    let isDrawing = false, lastX = 0, lastY = 0;
    let currentPermitId = null;
    let currentSignatureColor = "#000";
    let currentSignatureSize = 2.5;
    const ctx = DOM.signatureCanvas.getContext('2d', { willReadFrequently: true });
    let signatureHistory = [];

    const ALL_PLACEHOLDERS = { '{{NAME}}': 'soldierName', '{{RANK}}': 'rank', '{{MIL_ID}}': 'milId', '{{UNIT}}': 'unit', '{{START_DATE}}': 'startDate', '{{END_DATE}}': 'endDate', '{{DURATION}}': 'duration', '{{REASON}}': 'reason' };
    const OPTIONAL_FIELD_LABELS = {
        'nationality': 'الجنسية', 'bloodType': 'فصيلة الدم', 'religion': 'الديانة', 'nationalId': 'رقم الهوية الوطنية',
        'passportId': 'رقم جواز السفر', 'missionDetails': 'طبيعة المهمة', 'vehicleType': 'نوع المركبة',
        'vehiclePlate': 'رقم لوحة المركبة', 'weaponType': 'نوع السلاح', 'weaponSerial': 'رقم السلاح'
    };

    function initSignaturePad() {
        const resizeCanvas = () => {
            const ratio = Math.max(window.devicePixelRatio || 1, 1);
            DOM.signatureCanvas.width = DOM.signatureCanvas.offsetWidth * ratio;
            DOM.signatureCanvas.height = DOM.signatureCanvas.offsetHeight * ratio;
            ctx.scale(ratio, ratio);
            ctx.lineWidth = currentSignatureSize; ctx.lineCap = 'round'; ctx.strokeStyle = currentSignatureColor;
            if (signatureHistory.length > 0) ctx.putImageData(signatureHistory[signatureHistory.length - 1], 0, 0);
        };
        window.addEventListener('resize', resizeCanvas);
        resizeCanvas();
        const getCoords = e => {
            const rect = DOM.signatureCanvas.getBoundingClientRect();
            const touch = e.touches ? e.touches[0] : e;
            return [touch.clientX - rect.left, touch.clientY - rect.top];
        };
        const startDrawing = e => {
            e.preventDefault(); isDrawing = true;
            signatureHistory.push(ctx.getImageData(0, 0, DOM.signatureCanvas.width, DOM.signatureCanvas.height));
            [lastX, lastY] = getCoords(e);
        };
        const draw = e => {
            if (!isDrawing) return; e.preventDefault();
            const [x, y] = getCoords(e);
            ctx.beginPath(); ctx.moveTo(lastX, lastY); ctx.lineTo(x, y); ctx.stroke();
            [lastX, lastY] = [x, y];
        };
        const stopDrawing = () => { if (isDrawing) { isDrawing = false; updatePreview(); } };
        ['mousedown', 'touchstart'].forEach(evt => DOM.signatureCanvas.addEventListener(evt, startDrawing));
        ['mousemove', 'touchmove'].forEach(evt => DOM.signatureCanvas.addEventListener(evt, draw));
        ['mouseup', 'mouseleave', 'touchend'].forEach(evt => DOM.signatureCanvas.addEventListener(evt, stopDrawing));
    }

    function setupSignatureControls() {
        document.querySelectorAll('.signature-controls .color-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelector('.signature-controls .color-btn.active').classList.remove('active');
                btn.classList.add('active');
                ctx.strokeStyle = currentSignatureColor = btn.dataset.color;
            });
        });
        document.querySelectorAll('.signature-controls .size-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelector('.signature-controls .size-btn.active').classList.remove('active');
                btn.classList.add('active');
                ctx.lineWidth = currentSignatureSize = parseFloat(btn.dataset.size);
            });
        });
        DOM.undoSignature.addEventListener('click', () => {
            if (signatureHistory.length > 1) {
                signatureHistory.pop();
                ctx.putImageData(signatureHistory[signatureHistory.length - 1], 0, 0);
                updatePreview();
            } else { clearSignature(); }
        });
    }

    const clearSignature = () => {
         ctx.clearRect(0, 0, DOM.signatureCanvas.width, DOM.signatureCanvas.height);
         signatureHistory = []; updatePreview();
    }

    function updatePreview() {
        const templateKey = DOM.permitTemplate.value;
        let finalContent = DOM.contentEditor.value;
        Object.entries(ALL_PLACEHOLDERS).forEach(([p, id]) => {
            const val = DOM[id] ? DOM[id].value : '';
            finalContent = finalContent.replace(new RegExp(p, 'g'), val || '...');
        });
        let optionalDataHtml = '';
        Object.entries(OPTIONAL_FIELD_LABELS).forEach(([id, label]) => {
            if (DOM[id] && DOM[id].value) optionalDataHtml += `<div><strong>- ${label}:</strong> ${DOM[id].value}</div>`;
        });
        DOM.previewContent.innerHTML = finalContent.replace(/\\n/g, '<br>') + (optionalDataHtml ? `<div class="optional-data">${optionalDataHtml}</div>` : '');
        DOM.previewTitle.textContent = document.querySelector(`option[value="${templateKey}"]`).textContent;
        DOM.signaturePreviewImg.src = signatureHistory.length > 0 ? DOM.signatureCanvas.toDataURL() : '';
        const permitId = currentPermitId || 'جديد';
        DOM.previewSerial.textContent = permitId;
        DOM.serialContainer.textContent = `رقم التصريح: ${permitId}`;
    }

    async function saveCurrentState() {
        DOM.saveBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> جار الحفظ...';
        DOM.saveBtn.disabled = true;
        const permitData = {
            id: currentPermitId, templateKey: DOM.permitTemplate.value, content: DOM.contentEditor.value,
            signature: signatureHistory.length > 0 ? DOM.signatureCanvas.toDataURL() : '',
            stamp: DOM.stampPreviewImg.src || '', fontFamily: DOM.fontSelect.value, fontSize: DOM.fontSizeSlider.value,
            fontColor: DOM.fontColorPicker.value, rawData: {}
        };
        Object.values(ALL_PLACEHOLDERS).forEach(id => { if (DOM[id]) permitData.rawData[id] = DOM[id].value; });
        Object.keys(OPTIONAL_FIELD_LABELS).forEach(id => { if (DOM[id]) permitData.rawData[id] = DOM[id].value; });
        try {
            const response = await fetch('/api/permit/save', {
                method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(permitData)
            });
            const result = await response.json();
            if (result.success) {
                currentPermitId = result.id; alert('تم الحفظ بنجاح!');
                window.location.reload();
            } else { alert('حدث خطأ أثناء الحفظ: ' + result.message); }
        } catch (error) { console.error('Save error:', error); alert('فشل الاتصال بالخادم.');
        } finally {
            DOM.saveBtn.innerHTML = '<i class="fas fa-save"></i> حفظ التصريح'; DOM.saveBtn.disabled = false;
        }
    }

    function renderHistory(permits) {
        DOM.historyList.innerHTML = permits.length ? '' : '<p style="padding:10px; opacity:0.7;">السجل فارغ.</p>';
        permits.forEach(permit => {
            const item = document.createElement('li'); item.className = 'history-item';
            item.innerHTML = `<div class="history-item-header">
                <div class="history-item-info" data-id="${permit.id}">
                    <strong>${permit.templateName}</strong>
                    <p style="font-size:0.9em; opacity:0.8;">${permit.soldierName || 'غير مسمى'} - (رقم ${permit.id})</p>
                </div>
                <div class="history-item-actions">
                    <button class="history-btn edit" data-id="${permit.id}" title="تحميل"><i class="fas fa-edit"></i></button>
                    <button class="history-btn delete" data-id="${permit.id}" title="حذف"><i class="fas fa-trash"></i></button>
                </div></div>`;
            DOM.historyList.appendChild(item);
        });
    }

    async function loadPermit(id) {
        try {
            const response = await fetch(`/api/permit/load/${id}`);
            if (!response.ok) throw new Error('Permit not found');
            const permit = await response.json();
            currentPermitId = id; DOM.permitTemplate.value = permit.templateKey;
            Object.entries(permit.rawData).forEach(([key, value]) => { if (DOM[key]) DOM[key].value = value; });
            DOM.contentEditor.value = permit.content;
            clearSignature();
            if (permit.signature) {
                const img = new Image();
                img.onload = () => {
                    ctx.drawImage(img, 0, 0, DOM.signatureCanvas.width / window.devicePixelRatio, DOM.signatureCanvas.height / window.devicePixelRatio);
                    signatureHistory.push(ctx.getImageData(0, 0, DOM.signatureCanvas.width, DOM.signatureCanvas.height));
                };
                img.src = permit.signature;
            }
            DOM.stampPreviewImg.src = permit.stamp || '';
            DOM.stampPreviewImg.style.display = permit.stamp ? 'block' : 'none';
            DOM.fontSelect.value = permit.fontFamily || "'Amiri', serif";
            DOM.fontSizeSlider.value = permit.fontSize || 19;
            DOM.fontColorPicker.value = permit.fontColor || '#000000';
            applyFontSettings(); updatePreview(); alert(`تم تحميل التصريح رقم ${id}`);
        } catch (error) { console.error('Load error:', error); alert('فشل تحميل التصريح.'); }
    }

    async function deletePermit(id) {
        if (!confirm('هل أنت متأكد من حذف هذا التصريح نهائياً؟')) return;
        try {
            const response = await fetch(`/api/permit/delete/${id}`, { method: 'POST' });
            const result = await response.json();
            if(result.success) { alert('تم الحذف بنجاح.'); window.location.reload(); }
            else { alert('خطأ: ' + result.message); }
        } catch (error) { console.error('Delete error:', error); alert('فشل الاتصال بالخادم.'); }
    }

    async function newPermit() {
        currentPermitId = null;
        document.querySelectorAll('#sidebar input, #sidebar textarea').forEach(el => el.value = '');
        clearSignature(); DOM.stampPreviewImg.src = ''; DOM.stampPreviewImg.style.display = 'none';
        DOM.startDate.value = new Date().toISOString().split('T')[0];
        try {
            const response = await fetch(`/api/template/${DOM.permitTemplate.value}`);
            const data = await response.json(); DOM.contentEditor.value = data.content;
        } catch(error) { console.error("Could not fetch template content", error); DOM.contentEditor.value = ''; }
        updatePreview();
    }

    function toggleSidebar() { DOM.sidebar.classList.toggle('visible'); DOM.sidebarOverlay.classList.toggle('visible'); }

    async function captureAndSaveImage() {
        DOM.saveImageBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>'; DOM.saveImageBtn.disabled = true;
        try {
            await document.fonts.ready;
            const canvas = await html2canvas(DOM.permitPreview, { scale: 3, useCORS: true, backgroundColor: '#ffffff' });
            const link = document.createElement('a');
            link.download = `تصريح-${currentPermitId || 'جديد'}.png`; link.href = canvas.toDataURL('image/png'); link.click();
        } catch (e) { console.error('Image save failed:', e); alert('حدث خطأ. يرجى المحاولة مرة أخرى.');
        } finally { DOM.saveImageBtn.innerHTML = '<i class="fas fa-camera"></i> حفظ كصورة'; DOM.saveImageBtn.disabled = false; }
    }

    function applyFontSettings() {
        document.documentElement.style.setProperty('--preview-font-size', `${DOM.fontSizeSlider.value}px`);
        document.documentElement.style.setProperty('--preview-font-color', DOM.fontColorPicker.value);
        DOM.permitPreview.style.fontFamily = DOM.fontSelect.value;
    }

    function setupEventListeners() {
        DOM.sidebar.addEventListener('input', updatePreview);
        DOM.permitTemplate.addEventListener('change', newPermit);
        DOM.saveBtn.addEventListener('click', saveCurrentState);
        DOM.newBtn.addEventListener('click', () => { if (confirm('هل تريد بدء تصريح جديد؟')) newPermit(); });
        DOM.clearSignature.addEventListener('click', clearSignature);
        DOM.toggleSidebarBtn.addEventListener('click', toggleSidebar);
        DOM.sidebarOverlay.addEventListener('click', toggleSidebar);
        DOM.saveImageBtn.addEventListener('click', captureAndSaveImage);
        ['change', 'input'].forEach(evt => {
            DOM.fontSelect.addEventListener(evt, applyFontSettings); DOM.fontSizeSlider.addEventListener(evt, applyFontSettings);
            DOM.fontColorPicker.addEventListener(evt, applyFontSettings);
        });
        DOM.themeToggleBtn.addEventListener('click', () => {
            DOM.body.classList.toggle('dark-mode');
            localStorage.setItem('themeV7', DOM.body.classList.contains('dark-mode') ? 'dark' : 'light');
        });
        DOM.uploadStampBtn.addEventListener('click', () => DOM.stampUpload.click());
        DOM.stampUpload.addEventListener('change', function(e) {
            if (this.files && this.files[0]) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    DOM.stampPreviewImg.src = e.target.result;
                    DOM.stampPreviewImg.style.display = 'block'; updatePreview();
                }
                reader.readAsDataURL(this.files[0]);
            }
        });
        DOM.removeStampBtn.addEventListener('click', () => {
            DOM.stampPreviewImg.src = ''; DOM.stampPreviewImg.style.display = 'none'; updatePreview();
        });
        DOM.historyList.addEventListener('click', e => {
            const btn = e.target.closest('.history-btn'); const info = e.target.closest('.history-item-info');
            if (btn) {
                const id = parseInt(btn.dataset.id);
                if (btn.classList.contains('delete')) deletePermit(id);
                if (btn.classList.contains('edit')) loadPermit(id);
            } else if (info) { loadPermit(parseInt(info.dataset.id)); }
        });
        DOM.fullscreenEditBtn.addEventListener('click', () => { DOM.modalTextarea.value = DOM.contentEditor.value; DOM.editorModal.classList.add('visible'); });
        DOM.modalSaveBtn.addEventListener('click', () => { DOM.contentEditor.value = DOM.modalTextarea.value; DOM.editorModal.classList.remove('visible'); updatePreview(); });
        document.querySelectorAll('.accordion-details').forEach(details => {
            details.addEventListener('toggle', (e) => {
                if(e.target.open) {
                    document.querySelectorAll('.accordion-details').forEach(d => { if(d !== e.target) d.open = false; });
                }
            });
        });
    }

    function initialize() {
        initSignaturePad(); setupSignatureControls(); setupEventListeners();
        const savedTheme = localStorage.getItem('themeV7');
        if (savedTheme === 'dark') DOM.body.classList.add('dark-mode');
        renderHistory(initialPermits); // 'initialPermits' is defined in the HTML
        newPermit();
    }
    initialize();
});
"""

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>النظام العسكري الشامل لإدارة التصاريح</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cairo:wght@400;700&family=Tajawal:wght@400;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="/style.css">
</head>
<body>
    <div class="sidebar-overlay" id="sidebar-overlay"></div>
    <div id="sidebar">
        <div class="sidebar-header"><h2><i class="fas fa-cog"></i> لوحة التحكم</h2></div>
        <div class="sidebar-content">
            <div class="control-section">
                <div class="control-section-header">نموذج التصريح</div>
                <select id="permit-template">{{ TEMPLATE_OPTIONS|safe }}</select>
                <button class="btn btn-success" id="save-btn"><i class="fas fa-save"></i> حفظ التصريح</button>
                <button class="btn btn-primary" id="new-btn"><i class="fas fa-plus"></i> تصريح جديد</button>
            </div>
            <details class="accordion-details" open>
                <summary>البيانات الأساسية</summary>
                <div class="control-section">
                    <div class="input-group"><label for="soldier-name">الاسم</label><input type="text" id="soldier-name"></div>
                    <div class="input-group"><label for="rank">الرتبة</label><input type="text" id="rank"></div>
                    <div class="input-group"><label for="mil-id">الرقم العسكري</label><input type="text" id="mil-id"></div>
                    <div class="input-group"><label for="unit">الوحدة/الجهة</label><input type="text" id="unit"></div>
                    <div class="input-group"><label for="start-date">من تاريخ</label><input type="date" id="start-date"></div>
                    <div class="input-group"><label for="end-date">إلى تاريخ</label><input type="date" id="end-date"></div>
                    <div class="input-group"><label for="duration">المدة</label><input type="text" id="duration"></div>
                    <div class="input-group"><label for="reason">السبب/الوجهة</label><input type="text" id="reason"></div>
                </div>
            </details>
            <details class="accordion-details">
                <summary>بيانات شخصية إضافية</summary>
                <div class="control-section">
                    <div class="input-group"><label for="nationality">الجنسية</label><input type="text" id="nationality"></div>
                    <div class="input-group"><label for="blood-type">فصيلة الدم</label><input type="text" id="blood-type"></div>
                    <div class="input-group"><label for="religion">الديانة</label><input type="text" id="religion"></div>
                    <div class="input-group"><label for="national-id">رقم الهوية الوطنية</label><input type="text" id="national-id"></div>
                    <div class="input-group"><label for="passport-id">رقم جواز السفر</label><input type="text" id="passport-id"></div>
                </div>
            </details>
            <details class="accordion-details">
                <summary>معلومات المهمة/المركبة</summary>
                <div class="control-section">
                    <div class="input-group"><label for="mission-details">طبيعة المهمة</label><input type="text" id="mission-details"></div>
                    <div class="input-group"><label for="vehicle-type">نوع المركبة</label><input type="text" id="vehicle-type"></div>
                    <div class="input-group"><label for="vehicle-plate">رقم لوحة المركبة</label><input type="text" id="vehicle-plate"></div>
                    <div class="input-group"><label for="weapon-type">نوع السلاح</label><input type="text" id="weapon-type"></div>
                    <div class="input-group"><label for="weapon-serial">رقم السلاح</label><input type="text" id="weapon-serial"></div>
                </div>
            </details>
            <div class="control-section">
                <div class="control-section-header">محتوى المنشور</div>
                <textarea id="content-editor" rows="8"></textarea>
                <button class="btn btn-secondary" id="fullscreen-edit-btn"><i class="fas fa-expand"></i> تعديل في صفحة كاملة</button>
            </div>
            <div class="control-section">
                <div class="control-section-header">التوقيع اليدوي</div>
                <div class="signature-controls">
                    <div class="color-btn active" style="background-color: #000;" data-color="#000"></div><div class="color-btn" style="background-color: #0000ff;" data-color="#0000ff"></div><div class="color-btn" style="background-color: #8b0000;" data-color="#8b0000"></div>
                    <div class="size-btn" data-size="1">دقيق</div><div class="size-btn active" data-size="2.5">متوسط</div><div class="size-btn" data-size="5">عريض</div>
                </div>
                <div class="signature-pad"><canvas id="signature-canvas"></canvas></div>
                <div class="signature-buttons">
                    <button class="btn btn-warning" id="undo-signature"><i class="fas fa-undo"></i> تراجع</button>
                    <button class="btn btn-secondary" id="clear-signature"><i class="fas fa-eraser"></i> مسح</button>
                </div>
            </div>
            <div class="control-section">
                <div class="control-section-header">الختم الرسمي</div>
                <input type="file" id="stamp-upload" accept="image/*" style="display: none;">
                <button class="btn btn-secondary" id="upload-stamp-btn"><i class="fas fa-upload"></i> تحميل صورة الختم</button>
                <button class="btn btn-secondary" id="remove-stamp-btn"><i class="fas fa-trash"></i> إزالة الختم</button>
            </div>
            <div class="control-section">
                <div class="control-section-header">سجل التصاريح المحفوظة</div>
                <ul class="history-list" id="history-list"></ul>
            </div>
        </div>
    </div>
    <div id="main-content">
        <div class="toolbar">
            <div class="toolbar-group">
                <button class="btn btn-primary" id="toggle-sidebar-btn"><i class="fas fa-bars"></i> التحكم</button>
                <button class="btn btn-secondary" id="save-image-btn"><i class="fas fa-camera"></i> حفظ كصورة</button>
                <button class="btn btn-secondary" id="print-btn" onclick="window.print()"><i class="fas fa-print"></i> طباعة</button>
            </div>
            <div class="toolbar-group">
                <label>الخط:</label> <select id="font-select"><option value="'Amiri', serif">Amiri</option><option value="'Tajawal', sans-serif">Tajawal</option><option value="'Cairo', sans-serif">Cairo</option></select>
                <label>اللون:</label> <input type="color" id="font-color-picker" value="#000000">
                <label>الحجم:</label> <input type="range" id="font-size-slider" min="14" max="28" value="19" step="1">
            </div>
            <div class="toolbar-group">
                <button class="btn btn-secondary" id="theme-toggle-btn"><i class="fas fa-moon"></i></button>
            </div>
        </div>
        <div id="permit-wrapper">
            <div class="permit-preview">
                <p class="serial-number">الرقم: <span id="preview-serial"></span></p>
                <div class="permit-header">
                    <h1>بسم الله الرحمن الرحيم</h1><h2 id="preview-title"></h2>
                </div>
                <div class="permit-content" id="preview-content"></div>
                <div class="permit-footer">
                    <div class="footer-section"><p>رمز التحقق</p><div class="serial-container" id="serial-container"></div></div>
                    <div class="footer-section"><p>التوقيع</p><img id="signature-preview-img" src="" alt=""></div>
                    <div class="footer-section"><p>الختم الرسمي</p><img id="stamp-preview-img" src="" alt="صورة الختم"></div>
                </div>
            </div>
        </div>
    </div>
    <div id="editor-modal">
        <textarea id="modal-textarea"></textarea>
        <button class="btn btn-primary" id="modal-save-btn"><i class="fas fa-check"></i> حفظ وإغلاق</button>
    </div>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
    <script>const initialPermits = {{ INITIAL_PERMITS_JSON|safe }};</script>
    <script src="/main.js"></script>
</body>
</html>
"""

# --- 4. إعداد مسارات الخادم (Routes) ---

@app.route('/')
def index():
    """يعرض الصفحة الرئيسية ويملأها بالبيانات من قاعدة البيانات."""
    templates = Template.query.all()
    permits = Permit.query.order_by(Permit.id.desc()).all()
    template_options = "".join([f'<option value="{t.key_name}">{t.name}</option>' for t in templates])
    permits_json = json.dumps([
        {
            "id": p.id,
            "template_key": p.template_key,
            "soldierName": json.loads(p.data).get('soldierName', 'غير مسمى'),
            "templateName": Template.query.filter_by(key_name=p.template_key).first().name
        } for p in permits
    ])
    return render_template_string(HTML_TEMPLATE, TEMPLATE_OPTIONS=template_options, INITIAL_PERMITS_JSON=permits_json)

@app.route('/style.css')
def style_css():
    return Response(CSS_STYLES, mimetype='text/css')

@app.route('/main.js')
def main_js():
    return Response(JS_SCRIPT, mimetype='application/javascript')

# --- 5. واجهة برمجية (API) للتعامل مع البيانات ---

@app.route('/api/template/<template_key>')
def get_template_content(template_key):
    template = Template.query.filter_by(key_name=template_key).first_or_404()
    return jsonify({'content': template.content})

@app.route('/api/permit/save', methods=['POST'])
def save_permit():
    payload = request.get_json()
    permit_id = payload.get('id')
    permit = Permit.query.get(permit_id) if permit_id else Permit()
    
    permit.template_key = payload.get('templateKey')
    permit.data = json.dumps(payload.get('rawData', {}))
    permit.content_editor = payload.get('content')
    permit.signature = payload.get('signature')
    permit.stamp = payload.get('stamp')
    permit.font_family = payload.get('fontFamily')
    permit.font_size = payload.get('fontSize')
    permit.font_color = payload.get('fontColor')
    
    if not permit_id: db.session.add(permit)
    db.session.commit()
    return jsonify({'success': True, 'id': permit.id, 'message': 'Permit saved successfully.'})

@app.route('/api/permit/load/<int:permit_id>')
def load_permit(permit_id):
    permit = Permit.query.get_or_404(permit_id)
    template = Template.query.filter_by(key_name=permit.template_key).first()
    return jsonify({
        'id': permit.id, 'templateKey': permit.template_key, 'rawData': json.loads(permit.data),
        'content': permit.content_editor or template.content, 'signature': permit.signature,
        'stamp': permit.stamp, 'fontFamily': permit.font_family,
        'fontSize': permit.font_size, 'fontColor': permit.font_color
    })

@app.route('/api/permit/delete/<int:permit_id>', methods=['POST'])
def delete_permit(permit_id):
    permit = Permit.query.get(permit_id)
    if permit:
        db.session.delete(permit)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Permit deleted.'})
    return jsonify({'success': False, 'message': 'Permit not found.'}), 404


# --- 6. دالة لإضافة النماذج الافتراضية عند أول تشغيل ---
def seed_data():
    templates_data = {
        'leave_regular': { 'name': 'إجازة اعتيادية', 'title': 'تصريح إجازة اعتيادية', 'content': 'نظاماً، وبعد استحقاق المذكور أدناه للإجازة، فقد تقرر منحه:\n\nالرتبة/ {{RANK}}\nالاسم/ {{NAME}}\nالرقم العسكري/ {{MIL_ID}}\nالوحدة/ {{UNIT}}\n\nإجازة اعتيادية لمدة ({{DURATION}}) اعتباراً من تاريخ {{START_DATE}} وتنتهي بنهاية دوام يوم {{END_DATE}} لقضائها في {{REASON}}.\n\nعلى المذكور مباشرة عمله فور انتهاء إجازته. وعلى الجهات المختصة تسهيل مهمته.' },
        'mission_internal': { 'name': 'تكليف بمهمة', 'title': 'أمر تكليف بمهمة', 'content': 'بناءً على مقتضيات المصلحة العامة، يُكلّف:\n\nالرتبة/ {{RANK}}\nالاسم/ {{NAME}}\n\nبالقيام بمهمة رسمية في {{REASON}}، وذلك اعتباراً من تاريخ {{START_DATE}} ولمدة ({{DURATION}}).\n\nعلى المذكور التقيد بالتعليمات والأنظمة العسكرية.' },
        'vehicle_pass': { 'name': 'تصريح دخول مركبة', 'title': 'تصريح دخول مركبة', 'content': 'يُصرّح بدخول المركبة التابعة للمذكور أدناه إلى مرافق الوحدة:\n\nالرتبة/ {{RANK}}\nالاسم/ {{NAME}}\n\nوذلك لمدة ({{DURATION}}) تبدأ من {{START_DATE}}. يخضع التصريح لجميع إجراءات التفتيش الأمنية.' },
        'weapon_permit': { 'name': 'تصريح حمل سلاح', 'title': 'تصريح حمل ومرافقة سلاح', 'content': 'يُصرح للمذكور أدناه بحمل السلاح الرسمي الموضح أدناه أثناء تأدية الواجب:\n\nالرتبة/ {{RANK}}\nالاسم/ {{NAME}}\nالرقم العسكري/ {{MIL_ID}}\n\nهذا التصريح سارٍ لمدة ({{DURATION}}) اعتباراً من {{START_DATE}}. ويجب إبرازه عند الطلب.' },
        'promotion': { 'name': 'قرار ترقية', 'title': 'قرار ترقية', 'content': 'بناءً على الصلاحيات المخولة لنا، فقد تقرر ترقية:\n\nالرتبة/ {{RANK}}\nالاسم/ {{NAME}}\nالرقم العسكري/ {{MIL_ID}}\n\nإلى رتبة (( {{REASON}} )) اعتباراً من تاريخ {{START_DATE}}.\n\nنتمنى له دوام التوفيق والسداد في خدمة دينه ومليكه ووطنه.' },
        'clearance': { 'name': 'شهادة إخلاء طرف', 'title': 'شهادة إخلاء طرف', 'content': 'تشهد قيادة {{UNIT}} بأن المذكور أدناه:\n\nالرتبة/ {{RANK}}\nالاسم/ {{NAME}}\nالرقم العسكري/ {{MIL_ID}}\n\nقد أخلى طرفه من جميع العهد المسجلة عليه بالوحدة حتى تاريخه، وقد مُنحت له هذه الشهادة بناءً على طلبه لتقديمها إلى {{REASON}}.' },
    }
    with app.app_context():
        if Template.query.count() == 0:
            for key, value in templates_data.items():
                new_template = Template(key_name=key, name=value['name'], title=value['title'], content=value['content'])
                db.session.add(new_template)
            db.session.commit()

# --- 7. نقطة انطلاق البرنامج ---
with app.app_context():
    db.create_all()
seed_data()
app.run(host='0.0.0.0', port=8080)