const express = require('express')

const isValidPort = require('../../services/isValidPort')
const knockTcp = require('../../services/knockTcp')
const knockUdp = require('../../services/knockUdp')

const MAX_PORTS = 128

const router = express.Router()

router.post('/', checkPorts)

function invalid(res, code, message) {
  return res.status(400).json({ error: { code, message } })
}

async function checkPorts(req, res) {
  const { tcp = [], udp = [] } = req.body ?? {}

  if (!Array.isArray(tcp) || !Array.isArray(udp) || tcp.length + udp.length === 0)
    return invalid(res, 'INVALID_BODY', 'Body must list at least one port in "tcp" or "udp".')

  if (tcp.length + udp.length > MAX_PORTS)
    return invalid(res, 'TOO_MANY_PORTS', `A request can hold ${MAX_PORTS} ports at most.`)

  if (![...tcp, ...udp].every(isValidPort))
    return invalid(res, 'INVALID_PORT', 'Port must be between 1 and 65535.')

  const knockAll = (protocol, ports, knock) =>
    [...new Set(ports)].map(async (port) => ({ protocol, port, status: await knock(req.ip, port) }))

  const results = await Promise.all([
    ...knockAll('tcp', tcp, knockTcp),
    ...knockAll('udp', udp, knockUdp)
  ])

  return res.json({ ip: req.ip, results })
}

module.exports = router
