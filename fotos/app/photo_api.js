/* Photo calls: the set with its photos, the two-step upload (signed form → S3 → confirm), skipping a slot, removal and code lookup */
const load_product_set = () => api_request("GET", `/api/product-sets/${SET_ID}`);

async function skip_slot_on_server(product_id, kind, reason) {
  const skip = await api_request("POST", `/api/products/${encodeURIComponent(product_id)}/photos/${kind}/skip`, { reason });
  return { kind: skip.kind, reason: skip.reason, marked_at: skip.marked_at, marked_by: skip.marked_by };
}

const delete_saved_photo = (product_id, kind) => api_request("DELETE", `/api/products/${encodeURIComponent(product_id)}/photos/${kind}`);

const lookup_code = (code) => api_request("GET", `/api/products/lookup?code=${encodeURIComponent(code)}`);

async function upload_photo(product_id, kind, file, on_progress) {
  const form = await api_request("POST", "/api/photos/upload-form", { product_id, kind, content_type: file.type, size_bytes: file.size });
  await send_to_bucket(form.upload, file, on_progress);
  const photo = await api_request("POST", "/api/photos", { photo_key: form.photo_key });
  return { kind: photo.kind, url: photo.url, uploaded_at: photo.uploaded_at, uploaded_by: photo.uploaded_by };
}

// XMLHttpRequest instead of fetch because only it reports upload progress; a dropped connection rejects with TypeError like fetch
function send_to_bucket(upload, file, on_progress) {
  const form_data = new FormData();
  Object.entries(upload.fields).forEach(([name, value]) => form_data.append(name, value));
  form_data.append("file", file);
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.upload.onprogress = (event) => event.lengthComputable && on_progress(Math.round((event.loaded / event.total) * 100));
    request.onload = () => (request.status < 300 ? resolve() : reject(new ApiFailure(request.status, { error: "upload_rejected", message: "El servidor de fotos no aceptó el archivo" })));
    request.onerror = () => reject(new TypeError("Sin conexión"));
    request.open("POST", upload.url);
    request.send(form_data);
  });
}
