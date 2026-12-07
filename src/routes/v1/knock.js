const express = require('express')

const knockTcp = require('../../services/knockTcp')

const knockUdp = require('../../services/knockUdp')

const router = express.Router()

router.get('/tcp/:port', checkTcpPort)
router.get('/udp/:port', checkUdpPort)


function isValidPort(port) {
  return Number.isInteger(port)
    && port >= 1
    && port <= 65535
}


async function checkTcpPort(req, res) {
  const intPort = Number(req.params.port)

  if (typeof intPort !== 'number' || isNaN(intPort))
    return res.status(400).json({
      // FIXME - Standardize errors
      error: 'INVALID_PARAMETERS',
      message: 'Port must be a valid number.'
    })

  if (!isValidPort(intPort))
    return res.status(400).json({ 
      error: 'INVALID_PORT', 
      message: 'Port must be between 1 and 65535.'
    })

  const remoteIp = req.ip

  const portStatus = await knockTcp(remoteIp, [intPort])

  console.debug(`Request from ${remoteIp} for TCP port ${intPort}`)

  const status = portStatus.open.length > 0 ? 200 : 444

  console.debug(`TCP port ${intPort} on ${remoteIp} is ${portStatus.open.length > 0 ? 'open' : 'closed'}`)

  return res.status(status).json({ message: 'PORT_KNOCKED_SUCCESSFULLY'})
}


async function checkUdpPort(req, res) {
  const intPort = Number(req.params.port)

  if (typeof intPort !== 'number' || isNaN(intPort))
    return res.status(400).json({ 
      error: 'INVALID_PARAMETERS',
      message: 'Port must be a valid number.'
    })

  if (!isValidPort(intPort))
    return res.status(400).json({ 
      error: 'INVALID_PORT', 
      message: 'Port must be between 1 and 65535.'
    })

  const remoteIp = req.ip

  const portStatus = await knockUdp(remoteIp, [intPort])

  console.debug(`Request from ${remoteIp} for UDP port ${intPort}`)

  const status = portStatus.open.length > 0 ? 200 : 444

  console.debug(`UDP port ${intPort} on ${remoteIp} is ${portStatus.open.length > 0 ? 'open' : 'closed'}`)

  return res.status(status).json({ message: 'PORT_KNOCKED_SUCCESSFULLY'})
}

module.exports = router