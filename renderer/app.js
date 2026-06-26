// ════════════════════════════════════════════════════════════════
//  J.A.R.V.I.S. — Renderer / App Logic
// ════════════════════════════════════════════════════════════════

let speaking = false
let speakIntensity = 0
let micActive = false

// ── AGENTS ──────────────────────────────────────────────────────
const AGENTS = [
  { id: 'research',  name: 'Research',  status: 'standby' },
  { id: 'email',     name: 'Email',     status: 'standby' },
  { id: 'calendar',  name: 'Calendar',  status: 'standby' },
  { id: 'browser',   name: 'Browser',   status: 'standby' },
  { id: 'computer',  name: 'Computer',  status: 'standby' },
  { id: 'code',      name: 'Code',      status: 'standby' },
  { id: 'files',     name: 'Files',     status: 'standby' },
]

function renderAgents() {
  const list = document.getElementById('agent-list')
  list.innerHTML = AGENTS.map(a => `
    <div class="agent-row" id="agent-${a.id}">
      <span class="agent-name">${a.name}</span>
      <span class="agent-status ${a.status}">${a.status.toUpperCase()}</span>
    </div>
  `).join('')
}

function setAgentStatus(id, status) {
  const agent = AGENTS.find(a => a.id === id)
  if (agent) {
    agent.status = status
    const el = document.getElementById(`agent-${id}`)
    if (el) {
      el.querySelector('.agent-status').className = `agent-status ${status}`
      el.querySelector('.agent-status').textContent = status.toUpperCase()
    }
  }
}

// ── THINKING STREAM ──────────────────────────────────────────────
function addThought(text, type = '') {
  const scroll = document.getElementById('think-scroll')
  const line = document.createElement('div')
  line.className = `think-line ${type}`
  line.textContent = `› ${text}`
  scroll.appendChild(line)
  scroll.scrollTop = scroll.scrollHeight

  // Keep max 40 lines
  while (scroll.children.length > 40) {
    scroll.removeChild(scroll.firstChild)
  }
}

function setThinking(active) {
  document.getElementById('think-dot').classList.toggle('active', active)
}

// ── RESPONSE ────────────────────────────────────────────────────
function showResponse(text) {
  const el = document.getElementById('response-text')
  el.innerHTML = ''
  speaking = true
  setVoiceState('Speaking')
  activateWaveform(true)

  let i = 0
  const cursor = document.createElement('span')
  cursor.className = 'cursor'
  el.appendChild(cursor)

  const interval = setInterval(() => {
    if (i < text.length) {
      el.insertBefore(document.createTextNode(text[i]), cursor)
      i++
    } else {
      clearInterval(interval)
      cursor.remove()
      speaking = false
      setVoiceState('Listening')
      activateWaveform(false)
    }
  }, 22)
}

// ── VOICE STATE ──────────────────────────────────────────────────
function setVoiceState(state) {
  const el = document.getElementById('voice-state')
  el.textContent = state
  el.className = 'mv ' + (state === 'Listening' ? 'green' : state === 'Speaking' ? 'cyan' : 'amber')
}

// ── WAVEFORM ─────────────────────────────────────────────────────
function buildWaveform() {
  const wf = document.getElementById('waveform')
  wf.innerHTML = ''
  for (let i = 0; i < 14; i++) {
    const b = document.createElement('div')
    b.className = 'wb'
    b.style.animationDelay = `${i * 0.1}s`
    b.style.animationDuration = `${1.2 + Math.random() * 0.8}s`
    wf.appendChild(b)
  }
}

function activateWaveform(active) {
  document.querySelectorAll('.wb').forEach((b, i) => {
    if (active) {
      b.classList.add('active')
      b.style.animationDuration = `${0.15 + Math.random() * 0.2}s`
      b.style.animationDelay = `${i * 0.025}s`
    } else {
      b.classList.remove('active')
      b.style.animationDuration = `${1.2 + Math.random() * 0.8}s`
    }
  })
}

// ── SEND MESSAGE ─────────────────────────────────────────────────
function sendMessage() {
  const input = document.getElementById('user-input')
  const text = input.value.trim()
  if (!text) return
  input.value = ''

  addThought(`You: "${text}"`, 'highlight')
  setThinking(true)
  setVoiceState('Processing')
  document.getElementById('response-text').innerHTML = '<span class="dim">Thinking...</span>'

  // Send to Python brain if available, otherwise use demo mode
  if (window.jarvis) {
    window.jarvis.send(text)
  } else {
    // Demo mode — browser preview
    demoResponse(text)
  }
}

function demoResponse(text) {
  setTimeout(() => {
    addThought('Routing to Groq · Llama 3.1', '')
    setTimeout(() => {
      addThought('Model response received', '')
      setThinking(false)
      showResponse(`I understand, "${text}". I'm currently in demo mode — once the Python brain is connected I'll process this through the full AI stack and respond with real intelligence. All systems are standing by.`)
    }, 800)
  }, 600)
}

// ── MIC TOGGLE ───────────────────────────────────────────────────
function toggleMic() {
  micActive = !micActive
  const btn = document.getElementById('mic-btn')
  btn.classList.toggle('active', micActive)
  btn.textContent = micActive ? '● REC' : 'MIC'
  setVoiceState(micActive ? 'Listening (live)' : 'Listening')
  addThought(micActive ? 'Microphone armed — speak now' : 'Microphone disarmed', micActive ? 'highlight' : '')
}

// ── ENTER KEY ────────────────────────────────────────────────────
document.getElementById('user-input').addEventListener('keydown', e => {
  if (e.key === 'Enter') sendMessage()
})

// ── BRAIN OUTPUT (from Python via Electron IPC) ──────────────────
if (window.jarvis) {
  window.jarvis.onBrainOutput((raw) => {
    try {
      const msg = JSON.parse(raw)
      switch (msg.type) {
        case 'ready':
          document.getElementById('brain-status').textContent = 'Online'
          document.getElementById('fb-status').textContent = 'Connected'
          document.getElementById('fb-bar').style.width = '100%'
          addThought('Brain online — all systems nominal', 'highlight')
          break
        case 'thinking':
          addThought(msg.text, '')
          setThinking(true)
          break
        case 'response':
          setThinking(false)
          showResponse(msg.text)
          break
        case 'agent':
          setAgentStatus(msg.agent, msg.status)
          addThought(`Agent [${msg.agent}] → ${msg.status}`, 'agent')
          break
        case 'error':
          addThought(`Error: ${msg.text}`, 'error')
          setThinking(false)
          break
      }
    } catch (e) {
      addThought(raw, '')
    }
  })
}

// ── CLOCK ────────────────────────────────────────────────────────
function updateClock() {
  document.getElementById('clock').textContent = new Date().toTimeString().split(' ')[0]
  document.getElementById('date-str').textContent = new Date().toLocaleDateString('en-US', {
    weekday: 'long', month: 'long', day: 'numeric', year: 'numeric'
  }).toUpperCase()
}
setInterval(updateClock, 1000)
updateClock()

// ── UPTIME ───────────────────────────────────────────────────────
let sec = 0
setInterval(() => {
  sec++
  const h = String(Math.floor(sec/3600)).padStart(2,'0')
  const m = String(Math.floor((sec%3600)/60)).padStart(2,'0')
  const s = String(sec%60).padStart(2,'0')
  document.getElementById('uptime').textContent = `${h}:${m}:${s}`
  document.getElementById('entropy').textContent = (0.3 + Math.random() * 0.4).toFixed(3)
  document.getElementById('dimension').textContent = (3 + Math.sin(sec * 0.07) * 0.005).toFixed(3)
  // Simulate context growth
  const tokens = Math.min(sec * 12, 4096)
  document.getElementById('ctx-tokens').textContent = `${tokens.toLocaleString()} tokens`
  document.getElementById('ctx-bar').style.width = `${(tokens/4096)*100}%`
}, 1000)

// Simulated latency
setInterval(() => {
  document.getElementById('latency').textContent = (140 + Math.floor(Math.random() * 80)) + ' ms'
}, 2500)

// Simulated CPU
setInterval(() => {
  const cpu = 45 + Math.floor(Math.random() * 35)
  document.getElementById('cpu-val').textContent = cpu + '%'
  document.getElementById('cpu-bar').style.width = cpu + '%'
  document.getElementById('ram-val').textContent = (6 + Math.random() * 4).toFixed(1) + ' / 16 GB'
}, 2000)

// ── BACKGROUND CANVAS (stars + nebula) ──────────────────────────
const bgCanvas = document.getElementById('bg-canvas')
const bgCtx = bgCanvas.getContext('2d')
const stars = Array.from({ length: 300 }, () => ({
  x: Math.random(), y: Math.random(),
  r: Math.random() * 1.2,
  a: 0.1 + Math.random() * 0.7,
  tw: Math.random() * Math.PI * 2,
  ts: 0.004 + Math.random() * 0.009
}))

// ── CORE CANVAS ───────────────────────────────────────────────────
const coreCanvas = document.getElementById('core-canvas')
const coreCtx = coreCanvas.getContext('2d')
const CORE_SIZE = 340

function resizeCanvases() {
  bgCanvas.width = window.innerWidth
  bgCanvas.height = window.innerHeight
  coreCanvas.width = CORE_SIZE
  coreCanvas.height = CORE_SIZE
}
resizeCanvases()
window.addEventListener('resize', resizeCanvases)

const CX = CORE_SIZE / 2, CY = CORE_SIZE / 2
let T = 0

function drawBg() {
  bgCtx.clearRect(0, 0, bgCanvas.width, bgCanvas.height)
  bgCtx.fillStyle = '#000a12'
  bgCtx.fillRect(0, 0, bgCanvas.width, bgCanvas.height)

  // Nebula
  const nebulae = [
    { x: .2, y: .25, r: .32, c: [30,0,100] },
    { x: .8, y: .7,  r: .28, c: [0,50,160] },
    { x: .5, y: .08, r: .22, c: [60,0,140] },
  ]
  nebulae.forEach(n => {
    const nx = n.x * bgCanvas.width + Math.sin(T * .06 + n.x) * 40
    const ny = n.y * bgCanvas.height + Math.cos(T * .05 + n.y) * 30
    const nr = n.r * Math.min(bgCanvas.width, bgCanvas.height)
    const g = bgCtx.createRadialGradient(nx, ny, 0, nx, ny, nr)
    g.addColorStop(0, `rgba(${n.c[0]},${n.c[1]},${n.c[2]},.07)`)
    g.addColorStop(1, 'transparent')
    bgCtx.fillStyle = g
    bgCtx.fillRect(0, 0, bgCanvas.width, bgCanvas.height)
  })

  // Stars
  stars.forEach(s => {
    s.tw += s.ts
    const a = s.a * (.4 + .6 * Math.abs(Math.sin(s.tw)))
    bgCtx.beginPath()
    bgCtx.arc(s.x * bgCanvas.width, s.y * bgCanvas.height, s.r, 0, Math.PI * 2)
    bgCtx.fillStyle = `rgba(160,210,255,${a})`
    bgCtx.fill()
  })
}

function drawCore() {
  const ctx = coreCtx
  const si = speaking ? Math.min(1, speakIntensity + .04) : Math.max(0, speakIntensity - .025)
  speakIntensity = si
  ctx.clearRect(0, 0, CORE_SIZE, CORE_SIZE)

  // Corona
  const corona = ctx.createRadialGradient(CX, CY, 40, CX, CY, 160 + si * 40)
  corona.addColorStop(0, `rgba(0,200,255,${.07 + si * .1})`)
  corona.addColorStop(.4, `rgba(0,80,200,${.04 + si * .05})`)
  corona.addColorStop(1, 'transparent')
  ctx.fillStyle = corona
  ctx.fillRect(0, 0, CORE_SIZE, CORE_SIZE)

  // Rings
  const rings = [
    { r: 148, spd: .13, sides: 7, c: '0,200,255' },
    { r: 126, spd: -.2, sides: 5, c: '0,140,255' },
    { r: 104, spd: .3,  sides: 9, c: '40,0,220'  },
    { r: 84,  spd: -.45,sides: 6, c: '0,180,255' },
    { r: 66,  spd: .6,  sides: 4, c: '80,0,255'  },
  ]
  rings.forEach(ring => {
    ctx.save()
    ctx.translate(CX, CY)
    ctx.rotate(T * ring.spd)
    ctx.beginPath()
    for (let v = 0; v <= ring.sides; v++) {
      const a = (v / ring.sides) * Math.PI * 2
      v === 0
        ? ctx.moveTo(Math.cos(a) * ring.r, Math.sin(a) * ring.r)
        : ctx.lineTo(Math.cos(a) * ring.r, Math.sin(a) * ring.r)
    }
    ctx.strokeStyle = `rgba(${ring.c},${.12 + si * .14})`
    ctx.lineWidth = .9
    ctx.stroke()
    // orbiting dot
    ctx.beginPath()
    ctx.arc(ring.r, 0, 2 + si * 1.5, 0, Math.PI * 2)
    ctx.fillStyle = `rgba(${ring.c},${.8 + si * .2})`
    ctx.fill()
    ctx.restore()
    // dashed orbit circle
    ctx.beginPath()
    ctx.arc(CX, CY, ring.r, 0, Math.PI * 2)
    ctx.strokeStyle = `rgba(${ring.c},${.06 + si * .05})`
    ctx.lineWidth = .4
    ctx.setLineDash([3, 10])
    ctx.stroke()
    ctx.setLineDash([])
  })

  // Dark void ring
  const dv = ctx.createRadialGradient(CX, CY, 50, CX, CY, 140)
  dv.addColorStop(0, 'transparent')
  dv.addColorStop(.5, 'rgba(0,0,8,.4)')
  dv.addColorStop(1, 'transparent')
  ctx.fillStyle = dv
  ctx.beginPath()
  ctx.arc(CX, CY, 140, 0, Math.PI * 2)
  ctx.fill()

  // Waveform radial bars
  if (si > .02) {
    for (let i = 0; i < 44; i++) {
      const ang = (i / 44) * Math.PI * 2
      const h = (8 + Math.sin(T * 12 + i * .8) * 16 + Math.cos(T * 8 + i * 1.2) * 12 + Math.random() * 8) * si
      ctx.beginPath()
      ctx.moveTo(CX + Math.cos(ang) * 62, CY + Math.sin(ang) * 62)
      ctx.lineTo(CX + Math.cos(ang) * (62 + h), CY + Math.sin(ang) * (62 + h))
      ctx.strokeStyle = `rgba(0,220,255,${(.25 + Math.random() * .4) * si})`
      ctx.lineWidth = 1.2
      ctx.stroke()
    }
  }

  // Lightning arcs
  if (si > .15) {
    for (let i = 0; i < 5; i++) {
      const a1 = (i / 5) * Math.PI * 2 + T * 2
      const a2 = a1 + Math.PI * (.4 + Math.random() * .8)
      ctx.beginPath()
      ctx.moveTo(CX + Math.cos(a1) * 60, CY + Math.sin(a1) * 60)
      for (let s = 0; s < 4; s++) {
        const f = (s + 1) / 5
        const la = a1 + (a2 - a1) * f
        const lr = 60 + 45 * f + (Math.random() - .5) * 18
        ctx.lineTo(CX + Math.cos(la) * lr, CY + Math.sin(la) * lr)
      }
      ctx.strokeStyle = `rgba(0,220,255,${si * .3 * Math.random()})`
      ctx.lineWidth = .6 + Math.random()
      ctx.stroke()
    }
  }

  // Core hex
  const cR = 58 + si * 9 + Math.sin(T * 1.8) * 2.5
  ctx.save()
  ctx.translate(CX, CY)
  ctx.rotate(T * .07)
  ctx.beginPath()
  for (let v = 0; v < 6; v++) {
    const a = (v / 6) * Math.PI * 2
    v === 0 ? ctx.moveTo(Math.cos(a) * cR, Math.sin(a) * cR) : ctx.lineTo(Math.cos(a) * cR, Math.sin(a) * cR)
  }
  ctx.closePath()
  const hg = ctx.createRadialGradient(0, 0, 0, 0, 0, cR)
  hg.addColorStop(0, `rgba(0,230,255,${.16 + si * .22})`)
  hg.addColorStop(.4, `rgba(0,100,220,${.1 + si * .12})`)
  hg.addColorStop(.8, 'rgba(0,10,60,.15)')
  hg.addColorStop(1, 'rgba(0,3,15,.3)')
  ctx.fillStyle = hg
  ctx.fill()
  ctx.shadowBlur = 12 + si * 20
  ctx.shadowColor = '#00e5ff'
  ctx.strokeStyle = `rgba(0,220,255,${.55 + si * .4})`
  ctx.lineWidth = 1.5 + si * .8
  ctx.stroke()
  ctx.shadowBlur = 0
  // inner lines
  for (let v = 0; v < 6; v++) {
    const a = (v / 6) * Math.PI * 2
    ctx.beginPath()
    ctx.moveTo(0, 0)
    ctx.lineTo(Math.cos(a) * cR * .85, Math.sin(a) * cR * .85)
    ctx.strokeStyle = `rgba(0,180,255,${.07 + si * .07})`
    ctx.lineWidth = .5
    ctx.stroke()
  }
  ctx.restore()

  // Inner triangle
  ctx.save()
  ctx.translate(CX, CY)
  ctx.rotate(-T * .23)
  ctx.beginPath()
  for (let v = 0; v < 3; v++) {
    const a = (v / 3) * Math.PI * 2, r = 34 + si * 5
    v === 0 ? ctx.moveTo(Math.cos(a) * r, Math.sin(a) * r) : ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r)
  }
  ctx.closePath()
  ctx.strokeStyle = `rgba(80,0,255,${.4 + si * .4})`
  ctx.lineWidth = 1
  ctx.stroke()
  ctx.restore()

  // Inner square
  ctx.save()
  ctx.translate(CX, CY)
  ctx.rotate(T * .32)
  const sq = 22 + si * 5
  ctx.beginPath()
  ctx.rect(-sq, -sq, sq * 2, sq * 2)
  ctx.strokeStyle = `rgba(0,180,255,${.22 + si * .28})`
  ctx.lineWidth = .8
  ctx.stroke()
  ctx.restore()

  // Singularity
  const sR = 12 + si * 7 + Math.sin(T * 5) * 1.5
  const sg = ctx.createRadialGradient(CX, CY, 0, CX, CY, sR)
  sg.addColorStop(0, 'rgba(255,255,255,1)')
  sg.addColorStop(.3, `rgba(150,240,255,${.9 + si * .1})`)
  sg.addColorStop(.7, `rgba(0,180,255,.5)`)
  sg.addColorStop(1, 'transparent')
  ctx.fillStyle = sg
  ctx.beginPath()
  ctx.arc(CX, CY, sR, 0, Math.PI * 2)
  ctx.fill()
  ctx.shadowBlur = 20 + si * 30
  ctx.shadowColor = '#00e5ff'
  ctx.beginPath()
  ctx.arc(CX, CY, 4 + si * 2, 0, Math.PI * 2)
  ctx.fillStyle = '#fff'
  ctx.fill()
  ctx.shadowBlur = 0
  // spikes
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI + T * .04
    const len = 18 + si * 28
    const lg = ctx.createLinearGradient(CX, CY, CX + Math.cos(a) * len, CY + Math.sin(a) * len)
    lg.addColorStop(0, 'rgba(255,255,255,.3)')
    lg.addColorStop(1, 'transparent')
    ctx.strokeStyle = lg
    ctx.lineWidth = .8
    ctx.beginPath()
    ctx.moveTo(CX, CY)
    ctx.lineTo(CX + Math.cos(a) * len, CY + Math.sin(a) * len)
    ctx.stroke()
    ctx.beginPath()
    ctx.moveTo(CX, CY)
    ctx.lineTo(CX - Math.cos(a) * len, CY - Math.sin(a) * len)
    ctx.stroke()
  }
}

// ── MAIN ANIMATION LOOP ──────────────────────────────────────────
function loop(ts) {
  T = ts * .001
  drawBg()
  drawCore()
  requestAnimationFrame(loop)
}

// ── INIT ─────────────────────────────────────────────────────────
renderAgents()
buildWaveform()
requestAnimationFrame(loop)

// Boot sequence thoughts
setTimeout(() => addThought('Electron shell initialized', ''), 500)
setTimeout(() => addThought('Connecting to Python brain...', ''), 1000)
setTimeout(() => addThought('Loading AI model router', ''), 1600)
setTimeout(() => addThought('Voice pipeline armed — Whisper STT ready', 'highlight'), 2200)
setTimeout(() => addThought('All systems nominal. Awaiting command.', 'highlight'), 3000)

// Demo: simulate a thought stream every few seconds in browser preview
if (!window.jarvis) {
  setInterval(() => {
    const thoughts = [
      'Monitoring system resources...',
      'Firebase sync active',
      'Memory bank indexed — 0 conversations stored',
      'Model routing: Groq → Gemini Flash → Claude Haiku',
      'Wake word detector armed',
    ]
    addThought(thoughts[Math.floor(Math.random() * thoughts.length)], '')
  }, 8000)
}
