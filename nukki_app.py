import io
import os
import sys
import traceback
import webbrowser
import zipfile
from threading import Timer

from flask import Flask, request, send_file, jsonify
from PIL import Image, ImageOps

OUTPUT_DIR_NAME = "누끼결과"
PORT = 5050

app = Flask(__name__)

# exe로 실행하면 __file__은 임시 폴더라서, exe가 있는 폴더에 결과를 저장한다
if getattr(sys, "frozen", False):
    base_dir = os.path.dirname(sys.executable)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
output_dir = os.path.join(base_dir, OUTPUT_DIR_NAME)
os.makedirs(output_dir, exist_ok=True)
error_log_path = os.path.join(base_dir, "error.log")

INDEX_HTML = r"""
<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ctext y='.9em' font-size='90'%3E✂️%3C/text%3E%3C/svg%3E">
<title>누끼따기</title>
<style>
  :root{
    --bg:#0d0f14; --panel:#16191f; --elev:#1d2129; --line:#262b33;
    --txt:#e8eaf0; --muted:#949aa6; --accent:#7c5cff; --accent2:#6366f1;
    --r:14px; --ctrl:10px;
  }
  *{ box-sizing:border-box; }
  body{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
    background:var(--bg); color:var(--txt); margin:0; padding:0;
    background-image:radial-gradient(900px 500px at 100% -10%, rgba(124,92,255,.10), transparent 60%); }
  .wrap{ max-width:1100px; margin:0 auto; padding:40px 32px 64px; }
  header{ display:flex; align-items:center; gap:14px; margin-bottom:6px; }
  .logo{ width:44px; height:44px; border-radius:12px; display:grid; place-items:center;
    font-size:22px; background:linear-gradient(135deg,var(--accent),var(--accent2));
    box-shadow:0 6px 20px rgba(124,92,255,.35); }
  h1{ font-size:24px; font-weight:750; margin:0; letter-spacing:-.02em; }
  p.sub{ color:var(--muted); margin:10px 0 28px; font-size:14px; line-height:1.5; }
  #dropzone{ border:1.5px dashed #3a4150; border-radius:var(--r); padding:64px 20px;
    text-align:center; color:var(--muted); cursor:pointer; transition:.18s ease;
    background:var(--panel); font-size:15px; }
  #dropzone:hover{ border-color:var(--accent); color:var(--txt); }
  #opts{ display:flex; gap:22px; align-items:center; flex-wrap:wrap; margin-top:14px;
    background:#16191f; border:1px solid #262b33; border-radius:12px; padding:12px 16px; }
  #opts label{ display:flex; align-items:center; gap:9px; font-size:13px; color:#949aa6; }
  #opts input[type=range]{ width:130px; accent-color:#7c5cff; }
  #opts b{ color:#7c5cff; font-variant-numeric:tabular-nums; min-width:28px; }
  #opts .tip{ font-size:12px; color:#949aa6; }
  #opts .tip b{ color:#e8eaf0; }
  #dropzone.drag{ border-color:var(--accent); background:rgba(124,92,255,.08); color:#fff;
    transform:scale(1.005); }
  #results{ display:flex; flex-wrap:wrap; gap:18px; margin-top:30px; }
  .card{ background:var(--panel); border:1px solid var(--line); border-radius:var(--r);
    padding:12px; width:190px; transition:.18s ease; }
  .card:hover{ border-color:#39414f; transform:translateY(-2px); box-shadow:0 10px 26px rgba(0,0,0,.35); }
  .card img{ width:100%; height:180px; object-fit:contain; border-radius:9px;
    background:repeating-conic-gradient(#242a33 0% 25%, #1b2027 0% 50%) 50% / 18px 18px; }
  .card .name{ font-size:12px; color:var(--muted); margin:10px 2px 8px; word-break:break-all; line-height:1.4; }
  .card a{ display:block; text-align:center; text-decoration:none; color:#fff; font-weight:650;
    padding:8px 0; border-radius:var(--ctrl); font-size:13px;
    background:linear-gradient(135deg,var(--accent),var(--accent2)); }
  #status{ margin-top:18px; color:var(--accent); font-size:14px; min-height:20px; font-weight:600; }
  #zipall{ display:none; margin-top:20px; text-decoration:none; color:#fff; font-weight:650;
    padding:11px 20px; border-radius:var(--ctrl); font-size:14px;
    background:linear-gradient(135deg,var(--accent),var(--accent2)); box-shadow:0 6px 18px rgba(124,92,255,.3); }
</style>
</head>
<body>
 <div class="wrap">
  <header>
    <div class="logo">✂️</div>
    <h1>누끼따기</h1>
  </header>
  <p class="sub">노이즈·그런지 텍스처 이미지를 드래그하면 흰 배경만 투명하게 변환됩니다. · 완전 로컬 처리</p>
  <div id="dropzone">여기로 이미지 드래그 &nbsp;|&nbsp; 클릭해서 선택</div>
  <input type="file" id="fileInput" multiple accept="image/*" style="display:none">
  <div id="opts">
    <label>배경 기준 <input type="range" id="threshold" min="80" max="250" value="200">
      <b id="thVal">200</b></label>
    <label>경계 부드럽게 <input type="range" id="feather" min="0" max="30" value="6">
      <b id="ftVal">6</b></label>
    <span class="tip">피사체가 반투명하면 <b>배경 기준</b>을 올리고, 배경이 남으면 내리세요.</span>
  </div>
  <div id="status"></div>
  <a id="zipall" href="#">전체 ZIP으로 다운로드</a>
  <div id="results"></div>
 </div>

<script>
const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('fileInput');
const results = document.getElementById('results');
const status = document.getElementById('status');
const zipall = document.getElementById('zipall');
let doneCount = 0, totalCount = 0;

['threshold','feather'].forEach(id=>{
  const el=document.getElementById(id), out=document.getElementById(id==='threshold'?'thVal':'ftVal');
  el.addEventListener('input',()=>{ out.textContent=el.value; });
});
dropzone.addEventListener('click', () => fileInput.click());
dropzone.addEventListener('dragover', e => { e.preventDefault(); dropzone.classList.add('drag'); });
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('drag'));
dropzone.addEventListener('drop', e => {
  e.preventDefault(); dropzone.classList.remove('drag');
  handleFiles(e.dataTransfer.files);
});
fileInput.addEventListener('change', () => handleFiles(fileInput.files));

function handleFiles(files) {
  const imgs = Array.from(files).filter(f => f.type.startsWith('image/'));
  if (!imgs.length) return;
  totalCount += imgs.length; doneCount = 0;
  status.textContent = `처리 중... (0/${totalCount})`;
  imgs.forEach(uploadOne);
}

function uploadOne(file) {
  const fd = new FormData();
  fd.append('image', file);
  fd.append('threshold', document.getElementById('threshold').value);
  fd.append('feather', document.getElementById('feather').value);
  fetch('/remove', { method: 'POST', body: fd })
    .then(async r => {
      if (!r.ok) {
        const body = await r.json().catch(() => ({}));
        throw new Error(body.error || `서버 오류 (${r.status})`);
      }
      return r.blob();
    })
    .then(blob => {
      const url = URL.createObjectURL(blob);
      const name = file.name.replace(/\.[^.]+$/, '') + '.png';
      const card = document.createElement('div');
      card.className = 'card';
      card.innerHTML = `<img src="${url}"><div class="name">${name}</div>
                         <a href="${url}" download="${name}">다운로드</a>`;
      results.prepend(card);
      doneCount++;
      status.textContent = `완료 (${doneCount}/${totalCount})`;
      if (doneCount === totalCount) zipall.style.display = 'block';
    })
    .catch(err => {
      doneCount++;
      const msg = err.message === 'Failed to fetch'
        ? '서버 연결 안 됨 (앱을 다시 실행해줘)'
        : err.message;
      status.textContent = `오류 발생: ${file.name} - ${msg}`;
    });
}

zipall.addEventListener('click', e => {
  e.preventDefault();
  window.location = '/download_all';
});
</script>
</body>
</html>
"""


def whiten_to_alpha(input_bytes: bytes, threshold: int = 200, feather: int = 6) -> bytes:
    """밝은 배경을 투명하게 만든다.

    예전에는 '밝기'를 그대로 투명도로 써서 피사체까지 반투명해졌다.
    지금은 기준값(threshold)보다 어두우면 100% 불투명으로 확정하고,
    경계 부분(feather 폭)만 부드럽게 이어 붙인다.
    """
    img = Image.open(io.BytesIO(input_bytes)).convert("RGBA")
    gray = ImageOps.grayscale(img)
    gray = ImageOps.autocontrast(gray, cutoff=1)

    lo = max(0, threshold - max(1, feather))   # 이보다 어두우면 완전 불투명
    hi = min(255, threshold + max(1, feather))  # 이보다 밝으면 완전 투명

    # lo~hi 구간만 서서히 변하고, 나머지는 0 또는 255로 확정한다.
    lut = []
    for v in range(256):
        if v <= lo:
            lut.append(255)          # 어두움 → 불투명
        elif v >= hi:
            lut.append(0)            # 밝음 → 투명
        else:
            ratio = (v - lo) / (hi - lo)
            lut.append(int(round(255 * (1 - ratio))))
    alpha = gray.point(lut)

    img.putalpha(alpha)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@app.route("/")
def index():
    return INDEX_HTML


@app.route("/remove", methods=["POST"])
def remove_bg():
    file = request.files["image"]
    try:
        def _int(name, default, lo, hi):
            try:
                return max(lo, min(hi, int(request.form.get(name, default))))
            except (TypeError, ValueError):
                return default

        threshold = _int("threshold", 200, 1, 254)
        feather = _int("feather", 6, 0, 60)
        input_bytes = file.read()
        output_bytes = whiten_to_alpha(input_bytes, threshold, feather)

        name = os.path.splitext(file.filename)[0] + ".png"
        save_path = os.path.join(output_dir, name)
        with open(save_path, "wb") as f:
            f.write(output_bytes)

        return send_file(io.BytesIO(output_bytes), mimetype="image/png", download_name=name)
    except Exception as e:
        with open(error_log_path, "a", encoding="utf-8") as f:
            f.write(f"\n--- {file.filename} ---\n")
            f.write(traceback.format_exc())
        return jsonify({"error": f"{type(e).__name__}: {e}"}), 500


@app.route("/download_all")
def download_all():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in os.listdir(output_dir):
            if fname.lower().endswith(".png"):
                zf.write(os.path.join(output_dir, fname), fname)
    buf.seek(0)
    return send_file(buf, mimetype="application/zip", download_name="누끼결과.zip")


if __name__ == "__main__":
    Timer(1.0, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    app.run(port=PORT, debug=False)
