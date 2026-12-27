const net = require('net')

function knockTcp(ip, port, timeoutMs = 2000) {
  return new Promise((resolve) => {
    const socket = new net.Socket()

    const finish = (status) => {
      socket.destroy()
      resolve(status)
    }

    socket.setTimeout(timeoutMs)

    socket.once('connect', () => finish('open'))
    socket.once('timeout', () => finish('no_response'))
    socket.once('error', (err) => finish(err.code === 'ECONNREFUSED' ? 'refused' : 'no_response'))

    socket.connect(port, ip)
  })
}

module.exports = knockTcp
