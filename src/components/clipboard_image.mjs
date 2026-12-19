export default function({parentElement, data, setStateValue}) {
  const zone = parentElement.querySelector('.paste-zone');
  const input = parentElement.querySelector('.paste-input');
  const empty = parentElement.querySelector('.paste-empty');
  const preview = parentElement.querySelector('.paste-preview');
  const image = parentElement.querySelector('.preview-image');
  const fallback = parentElement.querySelector('.preview-fallback');
  const name = parentElement.querySelector('.preview-name');
  const type = parentElement.querySelector('.preview-type');
  const status = parentElement.querySelector('.upload-status');
  const replace = parentElement.querySelector('.replace-image');
  const remove = parentElement.querySelector('.remove-image');
  const browse = parentElement.querySelector('.browse-image');
  const controller = new AbortController();
  const options = {signal: controller.signal};

  function showFile(file) {
    status.textContent = '';
    if (!file) {
      empty.hidden = false;
      preview.hidden = true;
      image.hidden = true;
      fallback.hidden = true;
      image.removeAttribute('src');
      return;
    }
    empty.hidden = true;
    preview.hidden = false;
    image.hidden = true;
    fallback.hidden = false;
    fallback.textContent = 'Loading preview…';
    name.textContent = file.name;
    const format = file.type === 'image/png' ? 'PNG' : 'JPG';
    type.textContent = `${format} · ${(file.size / 1048576).toFixed(2)} MB`;
    image.src = `data:${file.type};base64,${file.data}`;
  }

  image.addEventListener('load', () => {
    image.hidden = false;
    fallback.hidden = true;
  }, options);
  image.addEventListener('error', () => {
    image.hidden = true;
    image.removeAttribute('src');
    fallback.textContent = 'Preview unavailable';
    fallback.hidden = false;
  }, options);

  function acceptImage(file) {
    if (!file) return;
    const mime = file.type.toLowerCase();
    if (!['image/png', 'image/jpeg'].includes(mime)) {
      status.textContent = 'Choose a PNG, JPG, or JPEG image.';
      return;
    }
    if (file.size > 500 * 1024 * 1024) {
      status.textContent = 'This image is larger than the 500 MB limit.';
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const encoded = String(reader.result).split(',', 2)[1] || '';
      const extension = mime === 'image/png' ? '.png' : '.jpg';
      const fileName = file.name && /\.(png|jpe?g)$/i.test(file.name)
        ? file.name : `review-screenshot${extension}`;
      const value = {name:fileName, type:mime, size:file.size, data:encoded};
      showFile(value);
      setStateValue('image', value);
    };
    reader.onerror = () => { status.textContent = 'The image could not be read. Try another file.'; };
    reader.readAsDataURL(file);
  }

  zone.addEventListener('click', event => {
    if (event.target.closest('button')) return;
    zone.focus();
  }, options);
  zone.addEventListener('keydown', event => {
    if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); input.click(); }
  }, options);
  browse.addEventListener('click', event => { event.stopPropagation(); input.value = ''; input.click(); }, options);
  replace.addEventListener('click', event => { event.stopPropagation(); input.value = ''; input.click(); }, options);
  remove.addEventListener('click', event => {
    event.stopPropagation();
    input.value = '';
    showFile(null);
    setStateValue('image', null);
  }, options);
  input.addEventListener('change', () => acceptImage(input.files && input.files[0]), options);
  zone.addEventListener('dragenter', event => { event.preventDefault(); zone.classList.add('is-dragging'); }, options);
  zone.addEventListener('dragover', event => { event.preventDefault(); zone.classList.add('is-dragging'); }, options);
  zone.addEventListener('dragleave', event => {
    if (!zone.contains(event.relatedTarget)) zone.classList.remove('is-dragging');
  }, options);
  zone.addEventListener('drop', event => {
    event.preventDefault(); zone.classList.remove('is-dragging');
    acceptImage(event.dataTransfer && event.dataTransfer.files[0]);
  }, options);
  zone.addEventListener('paste', event => {
    const items = Array.from(event.clipboardData?.items || []);
    const item = items.find(entry => entry.type.startsWith('image/'));
    if (item) {
      event.preventDefault();
      acceptImage(item.getAsFile());
    } else {
      status.textContent = 'No image was found in the clipboard.';
    }
  }, options);

  showFile(data?.image || null);
  return () => controller.abort();
}
