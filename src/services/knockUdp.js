const dgram = require('dgram')

function knockUdp(ip, port, timeoutMs = 2000) {
  return new Promise((resolve) => {
    const socket = dgram.createSocket('udp4')

    let settled = false

    const finish = (status) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      socket.close()
      resolve(status)
    }

    const timer = setTimeout(() => finish('no_response'), timeoutMs)

    socket.once('error', () => finish('no_response'))

    socket.once('message', (msg) => {
      finish(msg.toString() === 'PONG' ? 'open' : 'no_response')
    })

    socket.send(Buffer.from('PING'), port, ip)
  })
}

module.exports = knockUdp
