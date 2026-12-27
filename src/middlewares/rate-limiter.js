const rateLimit = require('express-rate-limit')

const checkLimiter = rateLimit({
  windowMs: 60 * 1000,
  max: 20,
  standardHeaders: true,
  legacyHeaders: false,
  message: (req) => {
    const message = 'Too many requests, please try again later.'

    return /^\/v2(\/|$)/i.test(req.path)
      ? { error: { code: 'RATE_LIMITED', message } }
      : { error: message }
  },
})

module.exports = checkLimiter