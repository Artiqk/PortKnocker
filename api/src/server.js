const { knockApp } = require('./app')
const { name, version } = require('../package.json')

const http = require('http')

// FIXME - Move address and port to env file
const port = process.env.PORT || 3000
http.createServer(knockApp).listen(port, '0.0.0.0', () => console.log(`${name} ${version} listening on port ${port}`))
