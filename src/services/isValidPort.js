function isValidPort(port) {
  return Number.isInteger(port) && port >= 1 && port <= 65535
}

module.exports = isValidPort
