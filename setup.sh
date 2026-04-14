#!/usr/bin/env bash
# =============================================================================
#  setup.sh — Levanta Odoo 17 desde cero y carga todos los datos del proyecto
#  Proyecto Gerenciales USAC — Jorge Andrés Mejía
# =============================================================================
set -euo pipefail

# ── Colores ───────────────────────────────────────────────────────────────────
GREEN="\033[92m"; YELLOW="\033[93m"; RED="\033[91m"; CYAN="\033[96m"; RESET="\033[0m"
ok()    { echo -e "${GREEN}  ✓ $*${RESET}"; }
warn()  { echo -e "${YELLOW}  ⚠ $*${RESET}"; }
err()   { echo -e "${RED}  ✗ $*${RESET}"; }
info()  { echo -e "${CYAN}  → $*${RESET}"; }
titulo(){ echo -e "\n${CYAN}$(printf '─%.0s' {1..60})\n  $*\n$(printf '─%.0s' {1..60})${RESET}"; }

# ── Configuración ─────────────────────────────────────────────────────────────
ODOO_URL="http://localhost:8069"
DB_NAME="admin"
ADMIN_USER="admin"
ADMIN_PASS="admin"
MASTER_PASS="admin"   # debe coincidir con admin_passwd en config/odoo.conf

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Módulos requeridos por el proyecto
MODULES="sale_management,purchase,stock,crm,mass_mailing"

# =============================================================================
echo -e "${CYAN}
╔══════════════════════════════════════════════════════════╗
║    SETUP ODOO 17 — PROYECTO GERENCIALES USAC             ║
║    Levanta contenedores · Crea BD · Instala módulos      ║
║    Carga datos de prueba                                 ║
╚══════════════════════════════════════════════════════════╝${RESET}
"

# ── 1. Verificar dependencias ─────────────────────────────────────────────────
titulo "1. Verificando dependencias..."

if ! command -v docker &>/dev/null; then
    err "Docker no está instalado. Instálalo desde https://docs.docker.com/get-docker/"
    exit 1
fi
ok "Docker encontrado: $(docker --version | head -1)"

if ! command -v python3 &>/dev/null; then
    err "Python 3 no está instalado."
    exit 1
fi
ok "Python3 encontrado: $(python3 --version)"

# ── 2. Asegurar contraseña maestra en texto plano ─────────────────────────────
titulo "2. Configurando contraseña maestra..."

CONF="${SCRIPT_DIR}/config/odoo.conf"
# Si el admin_passwd está hasheado (comienza con pbkdf2), lo reemplazamos con texto plano
python3 - <<EOF
import re, pathlib, sys
conf = pathlib.Path("${CONF}")
content = conf.read_text()
current = re.search(r"admin_passwd\s*=\s*(.*)", content)
val = current.group(1).strip() if current else ""
if val.startswith("\$"):
    print("  ⚠  admin_passwd estaba hasheado, restaurando a texto plano '${MASTER_PASS}'...")
    content = re.sub(r"admin_passwd\s*=.*", "admin_passwd = ${MASTER_PASS}", content)
    conf.write_text(content)
EOF
ok "admin_passwd = ${MASTER_PASS}"

# ── 3. Levantar contenedores ──────────────────────────────────────────────────
titulo "3. Levantando contenedores Docker..."

cd "$SCRIPT_DIR"

if docker ps --format '{{.Names}}' | grep -q "^odoo_app$"; then
    warn "Los contenedores ya están corriendo."
    # Si el config cambió, reiniciar Odoo para que tome el nuevo admin_passwd
    if grep -q "admin_passwd = ${MASTER_PASS}" "$CONF" 2>/dev/null; then
        info "Reiniciando Odoo para aplicar configuración..."
        docker restart odoo_app >/dev/null
    fi
else
    info "Ejecutando: docker compose up -d"
    docker compose up -d
    ok "Contenedores iniciados."
fi

# ── 4. Esperar a que PostgreSQL esté listo ────────────────────────────────────
titulo "4. Esperando a PostgreSQL..."

MAX_WAIT=60; WAITED=0
until docker exec odoo_db pg_isready -U odoo -q 2>/dev/null; do
    [ $WAITED -ge $MAX_WAIT ] && { err "PostgreSQL no respondió en ${MAX_WAIT}s. Revisa: docker logs odoo_db"; exit 1; }
    echo -n "."; sleep 2; WAITED=$((WAITED + 2))
done
echo ""; ok "PostgreSQL listo."

# ── 5. Esperar a que Odoo esté disponible ─────────────────────────────────────
titulo "5. Esperando a que Odoo inicie..."

odoo_ready() {
    curl -sf "${ODOO_URL}/web/database/list" \
        -H "Content-Type: application/json" \
        -d '{"jsonrpc":"2.0","method":"call","params":{}}' \
        -o /dev/null 2>/dev/null
}

MAX_WAIT=300; WAITED=0
until odoo_ready; do
    [ $WAITED -ge $MAX_WAIT ] && { err "Odoo no respondió en ${MAX_WAIT}s. Revisa: docker logs odoo_app"; exit 1; }
    echo -n "."; sleep 5; WAITED=$((WAITED + 5))
done
echo ""; ok "Odoo respondiendo en ${ODOO_URL}"

# ── 6. Crear base de datos si no existe ───────────────────────────────────────
titulo "6. Verificando base de datos '${DB_NAME}'..."

DB_LIST=$(curl -s "${ODOO_URL}/web/database/list" \
    -H "Content-Type: application/json" \
    -d '{"jsonrpc":"2.0","method":"call","params":{}}' 2>/dev/null)

if echo "$DB_LIST" | grep -q "\"${DB_NAME}\""; then
    warn "La base de datos '${DB_NAME}' ya existe, omitiendo creación."
else
    info "Creando base de datos '${DB_NAME}' (esto puede tardar 1-2 min)..."

    HTTP_CODE=$(curl -s -o /tmp/odoo_create_resp.html -w "%{http_code}" \
        -X POST "${ODOO_URL}/web/database/create" \
        -F "master_pwd=${MASTER_PASS}" \
        -F "name=${DB_NAME}" \
        -F "login=${ADMIN_USER}" \
        -F "password=${ADMIN_PASS}" \
        -F "phone=" \
        -F "lang=en_US" \
        -F "country_code=gt" 2>/dev/null)

    # 303 = redirect exitoso tras crear la BD
    if [ "$HTTP_CODE" != "303" ] && [ "$HTTP_CODE" != "200" ]; then
        err "Error HTTP ${HTTP_CODE} al crear la BD."
        exit 1
    fi

    # Verificar que no hubo error en el HTML de respuesta
    if grep -q "alert-danger" /tmp/odoo_create_resp.html 2>/dev/null; then
        MSG=$(grep -oP '(?<=alert-danger">)[^<]+' /tmp/odoo_create_resp.html | head -1)
        err "Error al crear BD: ${MSG}"
        err "Verifica que MASTER_PASS='${MASTER_PASS}' coincide con admin_passwd en config/odoo.conf"
        exit 1
    fi

    ok "Solicitud de creación enviada (HTTP ${HTTP_CODE})"

    # Esperar a que la BD aparezca en la lista
    info "Esperando que la BD termine de inicializarse..."
    MAX_WAIT=180; WAITED=0
    until curl -s "${ODOO_URL}/web/database/list" \
        -H "Content-Type: application/json" \
        -d '{"jsonrpc":"2.0","method":"call","params":{}}' 2>/dev/null | grep -q "\"${DB_NAME}\""; do
        [ $WAITED -ge $MAX_WAIT ] && { err "Timeout esperando inicialización. Revisa: docker logs odoo_app"; exit 1; }
        echo -n "."; sleep 5; WAITED=$((WAITED + 5))
    done
    echo ""; ok "Base de datos '${DB_NAME}' creada y lista."
fi

# ── 7. Instalar módulos requeridos ────────────────────────────────────────────
titulo "7. Instalando módulos requeridos..."

python3 - <<PYEOF
import xmlrpc.client, sys, time

HOST     = "${ODOO_URL}"
DB       = "${DB_NAME}"
USER     = "${ADMIN_USER}"
PASSWORD = "${ADMIN_PASS}"
MODULES  = "${MODULES}".split(",")

GREEN = "\033[92m"; YELLOW = "\033[93m"; RED = "\033[91m"; CYAN = "\033[96m"; RESET = "\033[0m"

try:
    common = xmlrpc.client.ServerProxy(f"{HOST}/xmlrpc/2/common")
    uid = common.authenticate(DB, USER, PASSWORD, {})
    if not uid:
        print(f"{RED}  ✗ Autenticación fallida{RESET}"); sys.exit(1)
    models = xmlrpc.client.ServerProxy(f"{HOST}/xmlrpc/2/object")
except Exception as e:
    print(f"{RED}  ✗ No se pudo conectar: {e}{RESET}"); sys.exit(1)

# Buscar módulos no instalados
to_install = models.execute_kw(DB, uid, PASSWORD, "ir.module.module", "search",
    [[["name", "in", MODULES], ["state", "!=", "installed"]]])

if not to_install:
    print(f"{GREEN}  ✓ Todos los módulos ya están instalados.{RESET}")
    sys.exit(0)

names = models.execute_kw(DB, uid, PASSWORD, "ir.module.module", "read",
    [to_install], {"fields": ["name"]})
print(f"{CYAN}  → Instalando: {', '.join(m['name'] for m in names)}{RESET}")
print(f"{CYAN}  → Esto puede tardar 2-5 minutos...{RESET}")

try:
    models.execute_kw(DB, uid, PASSWORD, "ir.module.module",
                      "button_immediate_install", [to_install])
    print(f"{GREEN}  ✓ Módulos instalados. Odoo se reiniciará automáticamente.{RESET}")
except Exception as e:
    # button_immediate_install reinicia Odoo; la conexión se puede cortar
    if "Connection refused" in str(e) or "RemoteDisconnected" in str(e):
        print(f"{YELLOW}  ⚠ Odoo se está reiniciando (normal al instalar módulos)...{RESET}")
    else:
        print(f"{RED}  ✗ Error instalando módulos: {e}{RESET}"); sys.exit(1)
PYEOF

# Esperar a que Odoo vuelva después del reinicio por instalación de módulos
info "Esperando que Odoo vuelva a estar disponible..."
MAX_WAIT=300; WAITED=0
until odoo_ready; do
    [ $WAITED -ge $MAX_WAIT ] && { err "Odoo no volvió en ${MAX_WAIT}s. Revisa: docker logs odoo_app"; exit 1; }
    echo -n "."; sleep 5; WAITED=$((WAITED + 5))
done
echo ""; ok "Odoo listo con módulos instalados."

# ── 8. Verificar login ────────────────────────────────────────────────────────
titulo "8. Verificando credenciales de acceso..."

AUTH_RESP=$(curl -s "${ODOO_URL}/xmlrpc/2/common" \
    -H "Content-Type: text/xml" \
    --data-binary "<?xml version='1.0'?>
<methodCall><methodName>authenticate</methodName>
<params>
  <param><value><string>${DB_NAME}</string></value></param>
  <param><value><string>${ADMIN_USER}</string></value></param>
  <param><value><string>${ADMIN_PASS}</string></value></param>
  <param><value><struct/></value></param>
</params></methodCall>" 2>/dev/null)

UID_VAL=$(echo "$AUTH_RESP" | python3 -c "
import sys, re
data = sys.stdin.read()
m = re.search(r'<(?:i4|int)>(\d+)</(?:i4|int)>', data)
print(m.group(1) if m else '0')
" 2>/dev/null)

if [ -z "$UID_VAL" ] || [ "$UID_VAL" = "0" ]; then
    err "No se pudo autenticar con '${ADMIN_USER}' / '${ADMIN_PASS}'."
    exit 1
fi
ok "Autenticado como uid=${UID_VAL}"

# ── 9. Ejecutar seeder de datos ───────────────────────────────────────────────
titulo "9. Cargando datos del proyecto..."

python3 "${SCRIPT_DIR}/scripts/odoo_automatizacion.py"

# ── Fin ───────────────────────────────────────────────────────────────────────
echo -e "${GREEN}
╔══════════════════════════════════════════════════════════╗
║  ✓  SETUP COMPLETADO EXITOSAMENTE                        ║
╚══════════════════════════════════════════════════════════╝${RESET}

${CYAN}Accede a Odoo:${RESET}   ${ODOO_URL}
${CYAN}Usuario:${RESET}         ${ADMIN_USER}
${CYAN}Contraseña:${RESET}      ${ADMIN_PASS}
${CYAN}Base de datos:${RESET}   ${DB_NAME}

${CYAN}Módulos instalados:${RESET}
  • Ventas (sale_management)
  • Compras (purchase)
  • Inventario (stock)
  • CRM (crm)
  • Email Marketing (mass_mailing)

${CYAN}Datos cargados:${RESET}
  • Productos y categorías
  • Clientes y Proveedores
  • Órdenes de Compra confirmadas
  • Pedidos y Cotizaciones de venta
  • Pipeline CRM con oportunidades
  • Plantillas de Email Marketing

${CYAN}Comandos útiles:${RESET}
  docker compose logs -f odoo   # ver logs en vivo
  docker compose down           # apagar contenedores
  docker compose down -v        # reset total (borra datos)
  ./setup.sh                    # volver a ejecutar (es idempotente)
"
