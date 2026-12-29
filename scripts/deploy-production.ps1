param(
    [string]$EnvFile = ".env.production"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $EnvFile)) {
    throw "Missing $EnvFile. Copy .env.production.example and fill in secrets first."
}

$composeArgs = @("--env-file", $EnvFile, "-f", "docker-compose.production.yml")
docker compose @composeArgs config | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Production Compose configuration is invalid." }

docker compose @composeArgs up -d --build
if ($LASTEXITCODE -ne 0) { throw "Production deployment failed." }

docker compose @composeArgs ps
