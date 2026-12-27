const express = require('express')
const helmet = require('helmet')


const checkLimiter = require('./middlewares/rate-limiter')
const v1Router = require('./routes/v1')
const v2Router = require('./routes/v2')
const { version } = require('../package.json')

const knockApp = express()

knockApp.set('trust proxy', 1)

knockApp.use(helmet())

// knockApp.use('/docs', helmet({ contentSecurityPolicy: false }), swaggerUi.serve, swaggerUi.setup(spec))

knockApp.get('/health', (req, res) => {
  res.status(200).json({
    status: 'ok',
    version
  })
})

knockApp.use('/', checkLimiter)

knockApp.use('/v2', v2Router)

knockApp.use('/', v1Router)

knockApp.use((req, res) => {
  res.status(404).json({ error: 'Not found' })
})

knockApp.use((err, req, res, next) => {
  console.error(err)
  res.status(500).json({ error: 'Internal server error' })
})

module.exports = {
  knockApp
}