const { app, BrowserWindow, ipcMain, systemPreferences } = require('electron')
const path = require('path')
const { spawn } = require('child_process')

let mainWindow
let pythonProcess

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1200,
    minHeight: 700,
    frame: false,           // frameless — pure HUD
    transparent: false,
    backgroundColor: '#000a12',
    titleBarStyle: 'hidden',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    }
  })

  mainWindow.loadFile('renderer/index.html')

  // Fullscreen toggle with F11
  mainWindow.webContents.on('before-input-event', (event, input) => {
    if (input.key === 'F11') mainWindow.setFullScreen(!mainWindow.isFullScreen())
    if (input.key === 'Escape' && mainWindow.isFullScreen()) mainWindow.setFullScreen(false)
  })
}

function startPythonBrain() {
  const brainPath = path.join(__dirname, 'brain', 'server.py')
  pythonProcess = spawn('python3', [brainPath], {
    stdio: ['pipe', 'pipe', 'pipe']
  })

  pythonProcess.stdout.on('data', (data) => {
    const msg = data.toString().trim()
    console.log('[Brain]', msg)
    if (mainWindow) {
      mainWindow.webContents.send('brain-output', msg)
    }
  })

  pythonProcess.stderr.on('data', (data) => {
    console.error('[Brain Error]', data.toString())
  })

  pythonProcess.on('close', (code) => {
    console.log('[Brain] exited with code', code)
  })
}

// Send user message to Python brain
ipcMain.on('user-message', (event, text) => {
  if (pythonProcess && pythonProcess.stdin.writable) {
    pythonProcess.stdin.write(JSON.stringify({ type: 'message', text }) + '\n')
  }
})

// Window controls
ipcMain.on('window-minimize', () => mainWindow.minimize())
ipcMain.on('window-maximize', () => {
  mainWindow.isMaximized() ? mainWindow.unmaximize() : mainWindow.maximize()
})
ipcMain.on('window-close', () => app.quit())

app.whenReady().then(() => {
  createWindow()
  startPythonBrain()
})

app.on('window-all-closed', () => {
  if (pythonProcess) pythonProcess.kill()
  app.quit()
})
