/* ============================================================
   BioMonitor Dashboard — Chart.js + Server-Sent Events (SSE)
   Escucha /api/stream/live y actualiza métricas + gráficas
   en tiempo real sin recargar la página.
   ============================================================ */

const MAX_PUNTOS = 60;   // ventana de 60 segundos a 1 Hz

// ── Paleta de colores ──────────────────────────────────────
const COLORS = {
  fc_normal:  '#10b981',   // emerald-500
  fc_anomala: '#ef4444',   // red-500
  fc_smooth:  '#06b6d4',   // cyan-500
  spo2:       '#3b82f6',   // blue-500
  temp:       '#f59e0b',   // amber-500
  grid:       '#334155',   // slate-700
  text:       '#94a3b8',   // slate-400
};

// ── Umbrales clínicos (espejo de config/umbrales.py) ──────
const UMBRALES = { fc_max: 120, fc_min: 50, spo2_min: 90, temp_max: 38.5 };

// ── Estado del paciente seleccionado ──────────────────────
let pacienteActual = null;
let datosGrafica = { labels: [], fc: [], spo2: [], temp: [], anomalas: [] };
let lastFeedTs = 0;

const HEALTH_BADGE = {
  normal: 'chip text-emerald-300 border-emerald-500/40 bg-emerald-900/20',
  warning: 'chip text-amber-300 border-amber-500/40 bg-amber-900/20',
  critical: 'chip text-red-300 border-red-500/40 bg-red-900/25',
  empty: 'chip text-slate-300 border-slate-600',
};

function setHealthBadge(el, text, state) {
  if (!el) return;
  el.className = HEALTH_BADGE[state] || HEALTH_BADGE.empty;
  el.textContent = text;
}

function actualizarIndicadoresClinicos(fc, spo2, temp) {
  const fcEl = document.getElementById('health-fc');
  const spo2El = document.getElementById('health-spo2');
  const tempEl = document.getElementById('health-temp');

  if (fc == null || spo2 == null || temp == null) {
    setHealthBadge(fcEl, 'Sin datos', 'empty');
    setHealthBadge(spo2El, 'Sin datos', 'empty');
    setHealthBadge(tempEl, 'Sin datos', 'empty');
    return;
  }

  const fcState = fc > UMBRALES.fc_max || fc < UMBRALES.fc_min ? 'critical' : 'normal';
  const spo2State = spo2 < UMBRALES.spo2_min ? 'critical' : 'normal';
  const tempState = temp > UMBRALES.temp_max ? 'warning' : 'normal';

  setHealthBadge(fcEl, `${fc} lpm`, fcState);
  setHealthBadge(spo2El, `${spo2}%`, spo2State);
  setHealthBadge(tempEl, `${temp} C`, tempState);
}

function agregarEventoLive(titulo, detalle, tone = 'slate') {
  const feed = document.getElementById('live-feed');
  if (!feed) return;
  const palette = {
    slate: 'border-slate-600/70 text-slate-300',
    success: 'border-emerald-500/40 text-emerald-300',
    warning: 'border-amber-500/40 text-amber-300',
    critical: 'border-red-500/40 text-red-300',
  };
  const li = document.createElement('li');
  li.className = `rounded-lg border bg-slate-900/50 px-2 py-2 ${palette[tone] || palette.slate}`;
  li.innerHTML = `
    <div class="flex items-center justify-between gap-2">
      <span class="font-semibold">${titulo}</span>
      <span class="text-[10px] opacity-80">${new Date().toLocaleTimeString()}</span>
    </div>
    <div class="text-[11px] opacity-90 mt-0.5">${detalle}</div>
  `;
  const esperando = feed.querySelector('li.text-slate-400');
  if (esperando) esperando.remove();
  feed.prepend(li);
  while (feed.children.length > 8) feed.removeChild(feed.lastChild);
}

function actualizarDistribucionSeveridad(alertas) {
  const total = alertas.length || 1;
  const count = { CRITICA: 0, ALTA: 0, MEDIA: 0 };

  alertas.forEach(a => {
    if (count[a.severidad] != null) count[a.severidad] += 1;
  });

  const criticaPct = (count.CRITICA / total) * 100;
  const altaPct = (count.ALTA / total) * 100;
  const mediaPct = (count.MEDIA / total) * 100;

  document.getElementById('sev-critica-count').textContent = count.CRITICA;
  document.getElementById('sev-alta-count').textContent = count.ALTA;
  document.getElementById('sev-media-count').textContent = count.MEDIA;
  document.getElementById('sev-critica-bar').style.width = `${criticaPct}%`;
  document.getElementById('sev-alta-bar').style.width = `${altaPct}%`;
  document.getElementById('sev-media-bar').style.width = `${mediaPct}%`;
}

// ── Config base Chart.js ──────────────────────────────────
Chart.defaults.color = COLORS.text;
Chart.defaults.font.family = "'Space Grotesk', 'Segoe UI', sans-serif";
Chart.defaults.font.size = 11;

function baseOpts(yLabel, yMin, yMax) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 300 },
    plugins: { legend: { display: true, position: 'top' } },
    scales: {
      x: {
        ticks: { maxTicksLimit: 8, maxRotation: 0 },
        grid: { color: COLORS.grid },
      },
      y: {
        min: yMin, max: yMax,
        ticks: { maxTicksLimit: 5 },
        grid: { color: COLORS.grid },
        title: { display: true, text: yLabel, color: COLORS.text },
      },
    },
  };
}

// ── Inicializar gráfica FC ────────────────────────────────
const ctxFC = document.getElementById('chart-fc').getContext('2d');
const chartFC = new Chart(ctxFC, {
  type: 'line',
  data: {
    labels: [],
    datasets: [{
      label: 'FC (lpm)',
      data: [],
      borderColor: COLORS.fc_normal,
      backgroundColor: 'rgba(16,185,129,0.08)',
      borderWidth: 2,
      pointRadius: 0,
      tension: 0.3,
      fill: true,
    }],
  },
  options: baseOpts('lpm', 20, 180),
});

// ── Inicializar gráfica SpO2 + Temperatura ────────────────
const ctxST = document.getElementById('chart-spo2-temp').getContext('2d');
const chartST = new Chart(ctxST, {
  type: 'line',
  data: {
    labels: [],
    datasets: [
      {
        label: 'SpO2 (%)',
        data: [],
        borderColor: COLORS.spo2,
        backgroundColor: 'rgba(59,130,246,0.08)',
        borderWidth: 2,
        pointRadius: 0,
        tension: 0.3,
        yAxisID: 'ySpo2',
        fill: true,
      },
      {
        label: 'Temp (°C)',
        data: [],
        borderColor: COLORS.temp,
        borderWidth: 1.5,
        pointRadius: 0,
        tension: 0.3,
        borderDash: [5, 3],
        yAxisID: 'yTemp',
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 300 },
    plugins: { legend: { display: true, position: 'top' } },
    scales: {
      x: { ticks: { maxTicksLimit: 8, maxRotation: 0 }, grid: { color: COLORS.grid } },
      ySpo2: {
        min: 70, max: 100, position: 'left',
        grid: { color: COLORS.grid },
        title: { display: true, text: 'SpO2 (%)', color: COLORS.spo2 },
        ticks: { maxTicksLimit: 5 },
      },
      yTemp: {
        min: 34, max: 42, position: 'right',
        grid: { drawOnChartArea: false },
        title: { display: true, text: 'Temp (°C)', color: COLORS.temp },
        ticks: { maxTicksLimit: 5 },
      },
    },
  },
});

// ── Agregar punto a las gráficas ──────────────────────────
function agregarPunto(label, fc, spo2, temp, esAnomal) {
  // FC - mantener línea limpia sin puntos
  chartFC.data.labels.push(label);
  chartFC.data.datasets[0].data.push(fc);

  // SpO2 + Temp - mantener línea limpia
  chartST.data.labels.push(label);
  chartST.data.datasets[0].data.push(spo2);
  chartST.data.datasets[1].data.push(temp);

  // Limitar ventana
  [chartFC, chartST].forEach(c => {
    if (!c) return;
    while (c.data.labels.length > MAX_PUNTOS) {
      c.data.labels.shift();
      c.data.datasets.forEach(ds => ds.data.shift());
    }
  });

  actualizarIndicadoresClinicos(fc, spo2, temp);

  chartFC.update('none');
  chartST.update('none');
}

// ── Cargar historial inicial del paciente ─────────────────
async function cargarHistorial(pacienteId) {
  const resp = await fetch(`/api/pacientes/${pacienteId}/datos`);
  const datos = await resp.json();
  const serie = datos.serie || {};

  // Reset gráficas
  [chartFC, chartST].forEach(c => {
    c.data.labels = [];
    c.data.datasets.forEach(ds => { ds.data = []; });
  });
  if (chartFC.data.datasets[0].pointBackgroundColor)
    chartFC.data.datasets[0].pointBackgroundColor = [];

  const labels = serie.labels || [];
  (serie.fc || []).forEach((fc, i) => {
    agregarPunto(labels[i] || '', fc, serie.spo2?.[i] || 0, serie.temp?.[i] || 0, serie.anomalas?.[i] || false);
  });

  // Info panel
  const res = datos.resumen || {};
  if (res.avg_fc) {
    document.getElementById('paciente-info').classList.remove('hidden');
    document.getElementById('info-fc').textContent    = `${res.avg_fc} lpm`;
    document.getElementById('info-spo2').textContent  = `${res.avg_spo2}%`;
    document.getElementById('info-temp').textContent  = `${res.avg_temp}°C`;
    document.getElementById('info-total').textContent = res.total;
    document.getElementById('info-anomalas').textContent = res.anomalas;
  }
}

// ── Selector de paciente ──────────────────────────────────
async function cargarSelectPacientes() {
  const pacientes = await fetch('/api/pacientes').then(r => r.json());
  const sel = document.getElementById('sel-paciente');
  const seleccionadoAntes = sel.value || pacienteActual || '';

  sel.innerHTML = '<option value="">Seleccionar...</option>';
  pacientes.forEach(p => {
    const opt = document.createElement('option');
    opt.value = p.paciente_id;
    opt.textContent = `${p.nombre} (${p.paciente_id})`;
    sel.appendChild(opt);
  });

  const existeSeleccionado = seleccionadoAntes && pacientes.some(p => p.paciente_id === seleccionadoAntes);
  const siguienteSeleccion = existeSeleccionado ? seleccionadoAntes : (pacientes[0]?.paciente_id || '');

  if (siguienteSeleccion) {
    sel.value = siguienteSeleccion;
    if (pacienteActual !== siguienteSeleccion) {
      pacienteActual = siguienteSeleccion;
      await cargarHistorial(pacienteActual);
      agregarEventoLive('Paciente activo', `Visualizando ${pacienteActual}`, 'success');
    }
  } else {
    pacienteActual = null;
    actualizarIndicadoresClinicos(null, null, null);
  }
}

document.getElementById('sel-paciente').addEventListener('change', e => {
  pacienteActual = e.target.value || null;
  if (pacienteActual) {
    cargarHistorial(pacienteActual);
    agregarEventoLive('Paciente activo', `Visualizando ${pacienteActual}`, 'success');
  } else {
    actualizarIndicadoresClinicos(null, null, null);
  }
});

// ── Métricas globales ─────────────────────────────────────
async function actualizarMetricas() {
  try {
    const d = await fetch('/api/dashboard').then(r => r.json());
    document.getElementById('m-pacientes').textContent  = d.total_pacientes ?? '—';
    document.getElementById('m-mediciones').textContent = d.total_mediciones?.toLocaleString() ?? '—';
    document.getElementById('m-alertas').textContent    = d.alertas_activas ?? '—';
    document.getElementById('m-criticas').textContent   = d.alertas_criticas ?? '—';
    document.getElementById('m-redis').textContent      = d.alertas_en_cache_redis ?? '—';
    document.getElementById('ultimo-update').textContent =
      'Actualizado: ' + new Date().toLocaleTimeString();
  } catch {}
}

// ── Tabla de alertas ──────────────────────────────────────
const SEV_CLS = {
  CRITICA: 'badge-critica',
  ALTA:    'badge-alta',
  MEDIA:   'badge-media',
};
const EST_CLS = {
  generada:  'bg-red-900/50 text-red-300',
  notificada:'bg-yellow-900/50 text-yellow-300',
  resuelta:  'bg-emerald-900/50 text-emerald-300',
};

async function actualizarTablaAlertas() {
  try {
    const alertas = await fetch('/api/alertas/activas').then(r => r.json());
    const tbody = document.getElementById('tabla-alertas');
    actualizarDistribucionSeveridad(alertas);
    if (!alertas.length) {
      tbody.innerHTML = '<tr><td colspan="8" class="py-6 text-center text-slate-500">Sin alertas activas.</td></tr>';
      return;
    }
    tbody.innerHTML = alertas.slice(0, 10).map(a => {
      const hora = a.timestamp?.substring(11, 19) ?? '—';
      return `
        <tr class="hover:bg-slate-700/20 transition-colors">
          <td class="py-2.5 pr-4 font-medium">${a.paciente_id}</td>
          <td class="py-2.5 pr-4 font-medium">${a.tipo_anomalia}</td>
          <td class="py-2.5 pr-4 text-red-400 font-semibold">${a.valor_detectado}</td>
          <td class="py-2.5 pr-4 text-slate-400">${a.umbral_esperado}</td>
          <td class="py-2.5 pr-4">
            <span class="px-2 py-0.5 rounded text-xs border ${SEV_CLS[a.severidad] || ''}">${a.severidad}</span>
          </td>
          <td class="py-2.5 pr-4">
            <span class="px-2 py-0.5 rounded text-xs ${EST_CLS[a.estado] || ''}">${a.estado}</span>
          </td>
          <td class="py-2.5 pr-4 text-slate-400 text-xs">${hora}</td>
          <td class="py-2.5">
            <button onclick="resolverDesde('${a.alerta_id}')"
              class="btn-ui btn-success">
              Resolver
            </button>
          </td>
        </tr>`;
    }).join('');
  } catch {}
}

async function resolverDesde(id) {
  await fetch(`/api/alertas/${id}/resolver`, { method: 'PATCH' });
  agregarEventoLive('Alerta resuelta', `Se resolvio ${id.substring(0, 8)}...`, 'success');
  actualizarTablaAlertas();
  actualizarMetricas();
}

// ── SSE — escuchar /api/stream/live ──────────────────────
function conectarSSE() {
  const es = new EventSource('/api/stream/live');

  es.addEventListener('medicion', e => {
    const d = JSON.parse(e.data);
    // Solo actualizar gráfica si el paciente seleccionado coincide
    if (pacienteActual && d.paciente_id === pacienteActual) {
      const hora = d.timestamp?.substring(11, 19) ?? '';
      const fc = parseInt(d.ritmo_cardiaco) || 80;
      const spo2 = parseFloat(d.spo2) || 95;
      const temp = parseFloat(d.temperatura) || 37;
      agregarPunto(hora, fc, spo2, temp, false);
    }
    const now = Date.now();
    if (now - lastFeedTs > 2200) {
      agregarEventoLive('Medicion', `${d.paciente_id} | FC ${d.ritmo_cardiaco} | SpO2 ${d.spo2}`, 'slate');
      lastFeedTs = now;
    }
    actualizarMetricas();
  });

  es.addEventListener('alerta', e => {
    const d = JSON.parse(e.data);
    // Marcar punto anómalo en gráfica si es el paciente actual
    if (pacienteActual && d.paciente_id === pacienteActual) {
      const last = chartFC.data.datasets[0].data.length - 1;
      if (last >= 0 && chartFC.data.datasets[0].pointBackgroundColor) {
        chartFC.data.datasets[0].pointBackgroundColor[last] = COLORS.fc_anomala;
        chartFC.data.datasets[0].pointRadius[last] = 5;
        chartFC.update('none');
      }
    }
    agregarEventoLive('Alerta detectada', `${d.paciente_id} | ${d.tipo_anomalia} (${d.severidad})`, 'critical');
    actualizarTablaAlertas();
    actualizarMetricas();

    // Flash breve solo en el chip de estado SSE para evitar cubrir toda la pantalla.
    const estadoSse = document.getElementById('sse-status')?.closest('.chip');
    if (estadoSse) {
      const bordePrevio = estadoSse.style.borderColor;
      const sombraPrevia = estadoSse.style.boxShadow;
      estadoSse.style.borderColor = 'rgba(239, 68, 68, 0.85)';
      estadoSse.style.boxShadow = '0 0 0 1px rgba(239, 68, 68, 0.55), 0 0 18px rgba(239, 68, 68, 0.22)';
      setTimeout(() => {
        estadoSse.style.borderColor = bordePrevio;
        estadoSse.style.boxShadow = sombraPrevia;
      }, 800);
    }
  });

  es.addEventListener('heartbeat', () => {
    document.getElementById('sse-status').textContent = 'En vivo';
  });

  es.onerror = () => {
    document.getElementById('sse-status').textContent = 'Reconectando...';
  };
}

// ── Arranque ──────────────────────────────────────────────
(async () => {
  await cargarSelectPacientes();
  await actualizarMetricas();
  await actualizarTablaAlertas();
  conectarSSE();
  setInterval(cargarSelectPacientes, 15000);
  setInterval(actualizarMetricas, 10000);
  setInterval(actualizarTablaAlertas, 5000);
})();
