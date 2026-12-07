const express = require('express')

const { knockTcp } = require('../../services/checkTcp')

const router = express.Router()

router.post('/tcp', checkTcpPort)
router.post('/udp', checkUdpPort)


function checkTcpPort(req, res) {
  if (!req.body || !req.body.ports)
    return res.status(400).json({ error: 'INVALID_BODY' })

  const { ports } = req.body

  if (ports.length === 0)
    return res.json({ 
      message: 'PORTS_KNOCKED_SUCCESSFULLY',
      data: {} 
    })

    const portsStatus = knockTcp(ports)

    return res.status(418).json({ message: 'WIP' })
}

function checkUdpPort(req, res) {
  return
}

module.exports = router