const express = require('express')

const isValidPort = require('../../services/isValidPort')
const knockTcp = require('../../services/knockTcp')
const knockUdp = require('../../services/knockUdp')

const router = express.Router()

router.get('/tcp/:port', checkPort(knockTcp))
router.get('/udp/:port', checkPort(knockUdp))

// Installed versions of the app rely on these exact status codes and bodies.
function checkPort(knock) {
  return async (req, res) => {
    const port = Number(req.params.port)

    if (Number.isNaN(port))
      return res.status(400).json({
        error: 'INVALID_PARAMETERS',
        message: 'Port must be a valid number.'
      })

    if (!isValidPort(port))
      return res.status(400).json({
        error: 'INVALID_PORT',
        message: 'Port must be between 1 and 65535.'
      })

    const status = await knock(req.ip, port)

    return res.status(status === 'open' ? 200 : 444).json({ message: 'PORT_KNOCKED_SUCCESSFULLY' })
  }
}

module.exports = router
