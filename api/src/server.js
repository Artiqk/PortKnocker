const { knockApp } = require('./app')

const http = require('http')

// FIXME - Move address and port to env file
http.createServer(knockApp).listen(
    process.env.PORT || 3000,
    '0.0.0.0'
)