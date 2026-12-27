const express = require('express')

const router = express.Router()

const knockRoutes = require('./knock')

router.use(express.json())

router.use('/knock', knockRoutes)

router.use((req, res) => {
  res.status(404).json({ error: { code: 'NOT_FOUND', message: 'Not found.' } })
})

router.use((err, req, res, next) => {
  // express.json() errors (malformed or oversized body) carry a 4xx status.
  if (err.status >= 400 && err.status < 500)
    return res.status(400).json({ error: { code: 'INVALID_BODY', message: 'Body must be valid JSON.' } })

  console.error(err)
  res.status(500).json({ error: { code: 'INTERNAL_ERROR', message: 'Internal server error.' } })
})

module.exports = router
