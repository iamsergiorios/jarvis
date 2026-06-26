const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('jarvis', {
  // Send text to Python brain
  send: (text) => ipcRenderer.send('user-message', text),

  // Receive output from Python brain (thinking, responses, agent updates)
  onBrainOutput: (callback) => ipcRenderer.on('brain-output', (_, data) => callback(data)),

  // Window controls
  minimize: () => ipcRenderer.send('window-minimize'),
  maximize: () => ipcRenderer.send('window-maximize'),
  close:    () => ipcRenderer.send('window-close'),
})
