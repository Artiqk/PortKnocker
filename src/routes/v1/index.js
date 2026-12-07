const express = require('express')

const router = express.Router()

const knockRoutes = require('./knock')

router.use('/knock', knockRoutes)

module.exports = router