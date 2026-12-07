const net = require('net')

// return {
//   open: [22, 80, 443],
//   closed: [445, 4444]
// }

function checkTcpPort(ip, port, timeoutMs = 2000) {
  return new Promise((resolve) => {
    const socket = new net.Socket()

    let settled = false

    const finish = (open) => {
      if (settled) return
      settled = true
      socket.destroy()
      resolve({ port, open })
    }

    socket.setTimeout(timeoutMs)

    socket.once('connect', () => finish(true))
    socket.once('timeout', () => finish(false))
    socket.once('error', () => finish(false))

    socket.connect(port, ip)
  })
}

async function knockTcp(ip, ports) {
  const results = await Promise.all(
    ports.map((port) => checkTcpPort(ip, port))
  )

  return {
    open: results.filter((r) => r.open).map((r) => r.port),
    closed: results.filter((r) => !r.open).map((r) => r.port)
  }
}

module.exports = knockTcp