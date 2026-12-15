const DEFAULT_PORT_OFFSET = process.pid % 1000;

export function phase13hPorts() {
  const configuredOffset = Number.parseInt(process.env.PHASE13H_PORT_OFFSET ?? "", 10);
  const offset = Number.isFinite(configuredOffset) && configuredOffset >= 0 && configuredOffset <= 1000
    ? configuredOffset
    : DEFAULT_PORT_OFFSET;
  return {
    backendPort: 18000 + offset,
    frontendPort: 13000 + offset,
  };
}
