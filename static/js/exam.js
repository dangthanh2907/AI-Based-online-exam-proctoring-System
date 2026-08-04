(() => {
  const app = document.querySelector('#exam');
  const video = document.querySelector('#video');
  const canvas = document.querySelector('#canvas');
  const saved = document.querySelector('#saved');
  const submitForm = document.querySelector('#submit');
  const monitor = document.querySelector('#monitor');
  let stream, analyser, audioData, lastImage = null, framePromise = null;
  let busy = false, monitoring = true, submitting = false;

  const csrf = () => document.cookie.match(/csrftoken=([^;]+)/)?.[1] || '';
  const post = (url, payload) => fetch(url, {
    method: 'POST',
    headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf()},
    body: JSON.stringify(payload),
  });

  function image() {
    if (!video.videoWidth) return null;
    // Ban webcam goc xu ly truc tiep anh camera. Gui anh rong 960 px va
    // JPEG chat luong 82% de giu dien thoai nho/bi che mot phan.
    canvas.width = 960;
    canvas.height = Math.round(960 * video.videoHeight / video.videoWidth);
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
    lastImage = canvas.toDataURL('image/jpeg', 0.82);
    return lastImage;
  }

  function audioLevel() {
    if (!analyser) return 0;
    analyser.getByteTimeDomainData(audioData);
    let sum = 0;
    for (const value of audioData) {
      const normalized = (value - 128) / 128;
      sum += normalized * normalized;
    }
    return Math.sqrt(sum / audioData.length);
  }

  async function browserEvent(type) {
    if (!monitoring) return;
    try { await post(app.dataset.event, {type, image: lastImage || image()}); } catch (_) {}
  }

  async function startCamera() {
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: {width: {ideal: 1280}, height: {ideal: 720}},
        audio: true,
      });
      video.srcObject = stream;
      const context = new AudioContext();
      const source = context.createMediaStreamSource(stream);
      analyser = context.createAnalyser();
      audioData = new Uint8Array(analyser.fftSize);
      source.connect(analyser);
      monitor.textContent = 'Camera hoạt động · đang chờ AI xác nhận';
      stream.getVideoTracks()[0].onended = () => browserEvent('CAMERA_OFF');
    } catch (_) {
      monitor.textContent = 'Không truy cập được camera';
      monitor.style.color = '#dc2626';
      browserEvent('CAMERA_OFF');
    }
  }

  async function sendFrame() {
    if (!monitoring || busy || !stream) return;
    const currentImage = image();
    if (!currentImage) return;
    busy = true;
    try {
      const response = await post(app.dataset.frame, {image: currentImage, audio: audioLevel()});
      const result = await response.json();
      if (!response.ok) throw new Error(result.ai_error || `HTTP ${response.status}`);
      if (!result.ai) {
        monitor.style.color = '#dc2626';
        monitor.textContent = `AI không hoạt động: ${result.ai_error || 'không rõ nguyên nhân'}`;
        return;
      }

      const detected = (result.detections || [])
        .map(item => `${item.label} ${Math.round((item.confidence || 0) * 100)}%`)
        .join(', ');
      if (result.events?.includes('PHONE')) {
        monitor.style.color = '#dc2626';
        monitor.textContent = 'Cảnh báo: phát hiện điện thoại';
      } else {
        monitor.style.color = '';
        monitor.textContent = detected
          ? `Giám sát AI đang hoạt động · Nhìn thấy: ${detected}`
          : 'Giám sát AI đang hoạt động';
      }
    } catch (error) {
      monitor.style.color = '#dc2626';
      monitor.textContent = `Mất kết nối giám sát: ${error.message}`;
    } finally {
      busy = false;
    }
  }

  document.querySelectorAll('.question').forEach(card => {
    const save = async () => {
      const choice = card.querySelector('input[type=radio]:checked');
      const text = card.querySelector('textarea');
      saved.textContent = 'Đang lưu…';
      const response = await post(app.dataset.save, {
        question_id: card.dataset.q,
        choice_id: choice?.value || null,
        text: text?.value || '',
        marked: card.querySelector('.mark input').checked,
      });
      saved.textContent = response.ok ? 'Đã lưu' : 'Chưa lưu';
      document.querySelector(`[data-target="${card.id}"]`).classList
        .toggle('done', !!choice || !!text?.value.trim());
    };
    card.querySelectorAll('input,textarea').forEach(element => {
      element.addEventListener(element.tagName === 'TEXTAREA' ? 'blur' : 'change', save);
    });
  });

  document.querySelectorAll('.nav button').forEach(button => {
    button.onclick = () => document.querySelector(`#${button.dataset.target}`)
      .scrollIntoView({behavior: 'smooth'});
  });

  const deadline = new Date(app.dataset.deadline).getTime();
  setInterval(() => {
    const remaining = Math.max(0, deadline - Date.now());
    const minutes = Math.floor(remaining / 60000);
    const seconds = Math.floor(remaining % 60000 / 1000);
    document.querySelector('#timer').textContent =
      `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
    if (!remaining && !submitting) submitForm.requestSubmit();
  }, 1000);

  document.addEventListener('visibilitychange', () => document.hidden && browserEvent('TAB_HIDDEN'));
  document.addEventListener('fullscreenchange', () => !document.fullscreenElement && browserEvent('FULLSCREEN_EXIT'));
  window.addEventListener('offline', () => browserEvent('NETWORK_LOST'));
  document.addEventListener('copy', () => browserEvent('COPY_PASTE'));
  document.addEventListener('paste', () => browserEvent('COPY_PASTE'));

  // Moi request web duoc pipeline quet day du. Request moi chi bat dau khi
  // request truoc da xong de khong tang tai CPU va tranh khoa SQLite.
  const frameTimer = setInterval(() => {
    if (!busy) framePromise = sendFrame();
  }, 1000);

  submitForm.addEventListener('submit', async event => {
    if (submitting) return;
    event.preventDefault();
    if (Date.now() < deadline && !confirm('Bạn chắc chắn muốn nộp bài?')) return;
    submitting = true;
    monitoring = false;
    clearInterval(frameTimer);
    saved.textContent = 'Đang hoàn tất giám sát…';
    try { await framePromise; } catch (_) {}
    stream?.getVideoTracks().forEach(track => { track.onended = null; });
    stream?.getTracks().forEach(track => track.stop());
    submitForm.submit();
  });

  const button = document.createElement('button');
  button.className = 'primary';
  button.style = 'position:fixed;z-index:99;left:50%;top:50%;transform:translate(-50%,-50%);box-shadow:0 0 0 100vmax rgba(5,18,30,.8)';
  button.textContent = 'Bật toàn màn hình và bắt đầu';
  button.onclick = async () => {
    try { await document.documentElement.requestFullscreen(); } catch (_) {}
    button.remove();
    startCamera();
  };
  document.body.appendChild(button);
})();
