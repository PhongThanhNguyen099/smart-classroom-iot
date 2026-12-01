'use strict';
const $ = id => document.getElementById(id);
const node = (tag, text = '', cls = '') => {const n = document.createElement(tag); n.textContent = text; n.className = cls; return n;};
const fmt = value => value ? new Date(value).toLocaleString('vi-VN') : '—';
const readingText = (key, value) => typeof value === 'number' && ['temperature','humidity'].includes(key) ? value.toFixed(2) : String(value);
let currentPage = 'overview', devices = {}, historyRows = [], settingsLoaded = false, busy = false, eventQuery = '';
let classroomDevice = 'classroom-node-01';
const titles = {'overview':'Tổng quan phòng học','devices-page':'Thiết bị & điều khiển','monitoring':'Giám sát môi trường','events-page':'Nhật ký sự kiện','settings-page':'Cài đặt hệ thống'};

async function api(path, body) {
  const response = await fetch(path, body === undefined ? {} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const result = await response.json();
  if (!response.ok) throw new Error(result.message || result.error || `HTTP ${response.status}`);
  return result;
}
function notice(text, error = false) {$(error ? 'error' : 'notice').textContent = text; $(error ? 'error' : 'notice').hidden = false;}
function navigate() {
  currentPage = location.hash.slice(1) in titles ? location.hash.slice(1) : 'overview';
  document.querySelectorAll('.page').forEach(p => p.hidden = p.id !== currentPage);
  document.querySelectorAll('[data-page]').forEach(a => a.classList.toggle('active', a.dataset.page === currentPage));
  $('page-title').textContent = titles[currentPage];
  requestAnimationFrame(drawAll);
}
window.addEventListener('hashchange', navigate);
window.addEventListener('resize', drawAll);

async function send(device, method, value) {
  try {
    const out = await api('/api/command', {device, method, value});
    notice(`Lệnh ${out.command.id}: đang chờ ACK. Xem kết quả trong lịch sử lệnh.`);
    await refresh();
  } catch (e) {notice(e.message, true);}
}
function deviceCard(id, state, controls) {
  const card = node('article', '', 'device');
  const top = node('div', '', 'device-top'), title = node('div');
  title.append(node('h3', id), node('small', state.type === 'combined' ? 'SENSOR + CONTROL NODE' : state.type === 'actuator' ? 'CONTROL NODE' : 'SENSOR NODE', 'muted'));
  top.append(title, node('span', state.online ? '● Online' : '● Offline', `badge ${state.online ? '' : 'warning'}`));
  card.append(top, node('span', state.simulated ? 'MÔ PHỎNG / TRẠNG THÁI LOGIC' : 'NODE PHẦN CỨNG', `badge ${state.simulated ? 'warning' : ''}`));
  if (state.demo_fields?.length) card.append(node('small', `Chức năng demo: ${state.demo_fields.join(', ')}`));
  if (state.capabilities) card.append(node('p', `Khả dụng: ${Object.keys(state.capabilities).filter(k => state.capabilities[k]).join(', ') || 'Chưa có cảm biến / đầu ra xác minh'}`));
  const readings = node('div', '', 'telemetry');
  for (const [key, value] of Object.entries(state.telemetry)) {
    const r = node('div', '', 'reading'); r.append(node('small', key), node('span', readingText(key, value))); readings.append(r);
    if (state.stale_fields?.includes(key) || state.capabilities?.[key] === false) r.append(node('small', 'Dữ liệu cũ / chức năng không khả dụng'));
  }
  if (!readings.childNodes.length) readings.append(node('p', 'Đã có heartbeat, chưa có số đo.'));
  card.append(readings, node('p', `Lần cuối: ${fmt(state.last_seen_iso)}`));
  if (state.last_command) card.append(node('p', `Lệnh gần nhất: ${state.last_command.status}`));
  if (controls && ['actuator','combined'].includes(state.type)) {
    const row = node('div', '', 'button-row');
    for (const [method, label] of [['setLed','LED'],['setFan','Quạt']]) for (const val of [true, false]) {
      if (state.capabilities?.[method === 'setLed' ? 'led' : 'fan'] === false) continue;
      const btn = node('button', `${label} ${val ? 'Bật' : 'Tắt'}`, val ? '' : 'secondary');
      btn.disabled = !state.online; btn.onclick = () => send(id, method, val); row.append(btn);
    }
    for (const mode of ['AUTO','MANUAL']) {const btn = node('button', mode, 'secondary'); btn.disabled = !state.online; btn.onclick = () => send(id, 'setMode', mode); row.append(btn);}
    if (state.capabilities?.rgb) {const label = node('label', 'RGB '), input = node('input'); input.type = 'color'; input.value = '#101010'; input.disabled = !state.online; input.onchange = () => send(id, 'setRgb', [1,3,5].map(i => parseInt(input.value.slice(i,i+2),16))); label.append(input); row.append(label);}
    card.append(row);
  }
  return card;
}
function eventRow(e) {
  const tr = node('tr');
  const first = node('td', `#${e.id}`); first.append(node('small', fmt(e.timestamp)));
  const device = node('td', e.device); device.append(node('small', e.kind));
  const severity = node('td'); severity.append(node('span', e.severity, `badge ${e.severity === 'info' ? '' : 'warning'}`));
  const detail = node('td', e.message), more = node('details'); more.append(node('summary', 'Telemetry snapshot'), node('pre', JSON.stringify(e.snapshot, null, 2))); detail.append(more);
  const status = node('td', e.resolved_at ? `Đã giải quyết · ${fmt(e.resolved_at)}` : (e.severity === 'info' ? 'Thông tin' : 'Đang mở'));
  if (e.acknowledged) status.append(node('small', 'Đã xác nhận đọc'));
  else {const btn = node('button', 'Xác nhận đọc', 'secondary'); btn.onclick = async () => {try {await api(`/api/events/${e.id}/ack`, {}); await refresh();} catch (error) {notice(error.message, true);}}; status.append(btn);}
  tr.append(first, device, severity, detail, status); return tr;
}
function renderCommands(commands) {
  $('commands').replaceChildren(...commands.map(c => {
    const row = node('tr'), id = node('td', c.id); id.append(node('small', fmt(c.created_at)));
    const status = node('td', c.status); status.append(node('small', c.detail), node('small', c.simulated ? 'Mô phỏng' : 'Node phần cứng'));
    row.append(id, node('td', c.device), node('td', `${c.method} = ${c.value}`), status, node('td', String(c.attempts))); return row;
  }));
  if (!commands.length) {const row = node('tr'), cell = node('td', 'Chưa có lệnh. Gửi một lệnh từ thiết bị điều khiển.'); cell.colSpan = 5; row.append(cell); $('commands').append(row);}
}
function chart(id, field, rows, color) {
  const canvas = $(id);
  if (!canvas || canvas.closest('[hidden]')) return;
  if (!canvas.dataset.logicalHeight) canvas.dataset.logicalHeight = canvas.getAttribute('height') || '230';
  const width = canvas.clientWidth, height = Number(canvas.dataset.logicalHeight);
  if (!width) return;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio; canvas.height = height * ratio; canvas.style.height = `${height}px`;
  const ctx = canvas.getContext('2d'); ctx.scale(ratio, ratio); ctx.font = '10px Segoe UI'; ctx.fillStyle = '#91a0b5';
  const points = rows.filter(r => typeof r.values[field] === 'number');
  if (!points.length) {ctx.fillText('Chưa có dữ liệu cho chỉ số này.', 18, height / 2); return;}
  const nums = points.map(r => r.values[field]); let min = Math.min(...nums), max = Math.max(...nums);
  const padding = Math.max((max - min) * .2, 1); min -= padding; max += padding;
  const left = 38, right = width - 15, top = 20, bottom = height - 35;
  for (let i = 0; i <= 4; i++) {const y = top + (bottom - top) * i / 4; ctx.strokeStyle = '#293343'; ctx.beginPath(); ctx.moveTo(left,y); ctx.lineTo(right,y); ctx.stroke(); ctx.fillText((max - (max-min)*i/4).toFixed(1),0,y+3);}
  const start = Date.parse(points[0].timestamp), end = Date.parse(points.at(-1).timestamp);
  const x = i => end > start ? left + (right-left)*(Date.parse(points[i].timestamp)-start)/(end-start) : (left+right)/2;
  const y = value => bottom - (bottom-top)*(value-min)/(max-min);
  ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.beginPath(); points.forEach((p,i) => i ? ctx.lineTo(x(i),y(p.values[field])) : ctx.moveTo(x(i),y(p.values[field]))); ctx.stroke();
  if (points.length === 1) {ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x(0),y(nums[0]),3,0,Math.PI*2); ctx.fill();}
  ctx.fillStyle = '#91a0b5'; ctx.fillText(new Date(start).toLocaleTimeString('vi-VN'),left,height-10); ctx.textAlign = 'right'; ctx.fillText(new Date(end).toLocaleTimeString('vi-VN'),right,height-10);
}
function drawAll() {
  chart('overview-chart','temperature',historyRows.filter(r => r.device === classroomDevice),'#70e2bd');
  const selected = historyRows.filter(r => r.device === $('history-device').value);
  chart('temp-chart','temperature',selected,'#70e2bd'); chart('humidity-chart','humidity',selected,'#73acff'); chart('light-chart','light',selected,'#f4c474');
}
async function refresh() {
  if (busy) return; busy = true;
  try {
    const [states,status,allEvents,filtered,commands,history] = await Promise.all([
      api('/api/state'),api('/api/status'),api('/api/events?limit=500'),api('/api/events?limit=500'+eventQuery),api('/api/commands'),api('/api/history?limit=600')]);
    devices = states; historyRows = history;
    classroomDevice = status.classroom_device || classroomDevice;
    $('error').hidden = true;
    $('updated').textContent = 'Cập nhật ' + new Date().toLocaleTimeString('vi-VN');
    $('mqtt-status').textContent = `CoreIOT: ${status.mqtt} · bỏ ${status.mqtt_dropped} gói`;
    $('transport-status').textContent = `Transport: ${status.transport} · Bridge: ${status.bridge?.online ? 'online' : 'offline'}`;
    $('mode-banner').textContent = status.simulation ? 'CHẾ ĐỘ MÔ PHỎNG · Các số đo và ACK được tạo bởi phần mềm. Đây không phải bằng chứng kiểm thử phần cứng.' : 'CHẾ ĐỘ SERIAL · Xem nhãn từng node để phân biệt dữ liệu demo trong firmware và dữ liệu phần cứng. ACK xác nhận trạng thái node, chưa đo phản hồi vật lý của tải.';
    $('mode-banner').classList.toggle('hardware', !status.simulation);
    $('simulation-controls').hidden = !status.simulation;
    const entries = Object.entries(states), online = entries.filter(([,s]) => s.online).length;
    $('online').textContent = online; $('total').textContent = `${entries.length} thiết bị · ${entries.length-online} offline`;
    const sensor = entries.find(([,s]) => 'temperature' in s.telemetry);
    $('temperature').textContent = sensor ? `${readingText('temperature', sensor[1].telemetry.temperature)} °C` : '—';
    $('humidity').textContent = sensor?.[1].telemetry.humidity !== undefined ? `${readingText('humidity', sensor[1].telemetry.humidity)} %` : '—';
    $('temperature-source').textContent = sensor ? `${sensor[0]} · ${sensor[1].demo_fields?.includes('temperature') ? 'mô phỏng' : 'phần cứng'}${sensor[1].online && !sensor[1].stale_fields?.includes('temperature') && sensor[1].capabilities?.temperature !== false ? '' : ' · dữ liệu cũ / không khả dụng'}` : 'Chưa có dữ liệu';
    $('active-events').textContent = allEvents.filter(e => e.severity !== 'info' && !e.resolved_at).length;
    for (const [id, controls] of [['devices',true],['overview-devices',false]]) $(id).replaceChildren(...(entries.length ? entries.map(([name,s]) => deviceCard(name,s,controls)) : [node('p','Chưa có thiết bị. Kiểm tra Serial hoặc chờ simulator khởi động.')]));
    $('recent-events').replaceChildren(...(allEvents.length ? allEvents.slice(0,4).map(e => {const row = node('div','','event-item'), content = node('div'); content.append(node('p',e.message),node('small',`${e.device} · ${fmt(e.timestamp)}`)); row.append(node('span','','event-mark'),content); return row;}) : [node('p','Chưa có sự kiện.')]));
    $('events').replaceChildren(...filtered.map(eventRow));
    if (!filtered.length) {const row = node('tr'), cell = node('td','Không có sự kiện khớp bộ lọc.'); cell.colSpan = 5; row.append(cell); $('events').append(row);}
    renderCommands(commands);
    const selected = $('history-device').value;
    if (entries.map(([name])=>name).join('|') !== Array.from($('history-device').options).map(o=>o.value).join('|')) {
      $('history-device').replaceChildren(...entries.map(([name]) => {const o = node('option',name); o.value = name; return o;}));
      if (states[selected]) $('history-device').value = selected;
    }
    $('history-summary').textContent = `${history.length} bản ghi gần nhất · ${history.some(r=>r.simulated) ? 'Có dữ liệu mô phỏng, xem nhãn từng node.' : 'Xem cấu hình driver để xác nhận đơn vị.'}`;
    if (!settingsLoaded) {for (const [key,val] of Object.entries(status.thresholds)) $('settings-form').elements[key].value = val; settingsLoaded = true;}
    drawAll();
  } catch(e) {notice(`Không cập nhật được Gateway: ${e.message}. Dữ liệu đang hiển thị có thể đã cũ.`,true);} finally {busy = false;}
}
$('filters').onsubmit = event => {event.preventDefault(); eventQuery = '&'+new URLSearchParams(new FormData(event.target)); refresh();};
$('history-device').onchange = drawAll;
$('settings-form').onsubmit = async event => {event.preventDefault(); try {const body = Object.fromEntries([...new FormData(event.target)].map(([k,v])=>[k,Number(v)])); await api('/api/settings',body); notice('Đã lưu ngưỡng vào SQLite.'); refresh();} catch(e) {notice(e.message,true);}};
async function simulate(body) {try {await api('/api/simulation',body); $('sim-result').textContent = 'Đã áp dụng: '+JSON.stringify(body); refresh();} catch(e) {notice(e.message,true);}}
$('go-offline').onclick = () => simulate({device:$('sim-device').value,offline:true});
$('go-online').onclick = () => simulate({device:$('sim-device').value,offline:false});
$('drop-ack').onchange = event => simulate({drop_ack:event.target.checked});
navigate(); refresh(); setInterval(refresh,2000);
