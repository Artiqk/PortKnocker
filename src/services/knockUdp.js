const dgram = require('dgram')

function checkUdpPort(ip, port, timeoutMs = 2000) {
  return new Promise((resolve) => {
    const socket = dgram.createSocket('udp4')

    let settled = false

    const finish = (open) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      socket.close()
      resolve({ port, open })
    }

    const timer = setTimeout(() => finish(false), timeoutMs)

    socket.once('error', () => finish(false))
    
    socket.once('message', (msg) => {
      finish(msg.toString() === 'PONG')
    })

    socket.send(Buffer.from('PING'), port, ip)
  })
}

async function knockUdp(ip, ports) {
  const results = await Promise.all(
    ports.map((port) => checkUdpPort(ip, port))
  )

  return {
    open: results.filter((r) => r.open).map((r) => r.port),
    closed: results.filter((r) => !r.open).map((r) => r.port),
  }
}

module.exports = knockUdp