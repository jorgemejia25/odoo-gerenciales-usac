#!/usr/bin/env python3
"""
Script de automatización Odoo 17 - Proyecto Gerenciales USAC
Automatiza: productos, clientes, proveedores, órdenes de compra,
            cotizaciones, pipeline CRM y campañas de email marketing.

Uso:
    python3 odoo_automatizacion.py

Requiere:
    pip install xmlrpc  (incluido en stdlib de Python 3)
    Odoo corriendo en localhost:8069
"""

import xmlrpc.client
import csv
import sys
import time
from pathlib import Path

# ─── Configuración de conexión ────────────────────────────────────────────────
HOST     = "http://localhost:8069"
DB       = "admin"          # Nombre de la base de datos Odoo
USER     = "admin"         # Usuario administrador
PASSWORD = "admin"         # Contraseña (ajusta si es distinta)

BASE_DIR = Path(__file__).parent.parent / "importacion"

# ─── Colores para output ──────────────────────────────────────────────────────
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
RESET  = "\033[0m"

def ok(msg):  print(f"{GREEN}  ✓ {msg}{RESET}")
def warn(msg): print(f"{YELLOW}  ⚠ {msg}{RESET}")
def err(msg): print(f"{RED}  ✗ {msg}{RESET}")
def info(msg): print(f"{CYAN}  → {msg}{RESET}")
def titulo(msg): print(f"\n{CYAN}{'─'*60}\n  {msg}\n{'─'*60}{RESET}")


# ─── Conexión XML-RPC ─────────────────────────────────────────────────────────
def conectar():
    titulo("Conectando a Odoo...")
    try:
        common = xmlrpc.client.ServerProxy(f"{HOST}/xmlrpc/2/common")
        uid    = common.authenticate(DB, USER, PASSWORD, {})
        if not uid:
            err("Autenticación fallida. Verifica DB, usuario y contraseña.")
            sys.exit(1)
        models = xmlrpc.client.ServerProxy(f"{HOST}/xmlrpc/2/object")
        ok(f"Conectado como uid={uid} a la base '{DB}'")
        return uid, models
    except Exception as e:
        err(f"No se pudo conectar: {e}")
        err("Asegúrate de que Odoo esté corriendo: docker compose up -d")
        sys.exit(1)


def call(models, uid, model, method, args=None, kwargs=None):
    return models.execute_kw(DB, uid, PASSWORD, model, method,
                             args or [], kwargs or {})


# ─── 1. CATEGORÍAS DE PRODUCTOS ───────────────────────────────────────────────
def crear_categorias(models, uid):
    titulo("1. Creando categorías de productos...")
    categorias = [
        ("Tecnología", None),
        ("Tecnología / Computadoras", "Tecnología"),
        ("Tecnología / Periféricos",  "Tecnología"),
        ("Tecnología / Monitores",    "Tecnología"),
        ("Tecnología / Audio",        "Tecnología"),
        ("Tecnología / Almacenamiento","Tecnología"),
        ("Tecnología / Accesorios",   "Tecnología"),
        ("Tecnología / Impresoras",   "Tecnología"),
        ("Tecnología / Consumibles",  "Tecnología"),
        ("Tecnología / Redes",        "Tecnología"),
        ("Mobiliario",                None),
        ("Mobiliario / Oficina",      "Mobiliario"),
        ("Papelería",                 None),
        ("Papelería / Papel",         "Papelería"),
    ]
    id_map = {}
    for nombre, padre in categorias:
        existing = call(models, uid, "product.category", "search",
                        [[["name", "=", nombre.split(" / ")[-1]]]])
        if existing:
            id_map[nombre] = existing[0]
            warn(f"Categoría ya existe: {nombre}")
            continue
        vals = {"name": nombre.split(" / ")[-1]}
        if padre and padre in id_map:
            vals["parent_id"] = id_map[padre]
        cat_id = call(models, uid, "product.category", "create", [vals])
        id_map[nombre] = cat_id
        ok(f"Creada: {nombre} (id={cat_id})")
    return id_map


# ─── 2. IMPORTAR PRODUCTOS ────────────────────────────────────────────────────
def importar_productos(models, uid, cat_map):
    titulo("2. Importando productos desde CSV...")
    csv_path = BASE_DIR / "productos.csv"
    creados = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ref  = row["Internal Reference"]
            nombre = row["Name"]

            existing = call(models, uid, "product.template", "search",
                            [[["default_code", "=", ref]]])
            if existing:
                warn(f"Producto ya existe: {ref} - {nombre}")
                continue

            cat_name = row["Category"]
            cat_id   = cat_map.get(cat_name, False)

            uom_ids = call(models, uid, "uom.uom", "search",
                           [[["name", "=", "Units"]]])
            uom_id  = uom_ids[0] if uom_ids else False

            vals = {
                "name":            nombre,
                "default_code":    ref,
                "list_price":      float(row["Sales Price"]),
                "standard_price":  float(row["Cost"]),
                "categ_id":        cat_id,
                "type":            "product",
                "sale_ok":         row["Can be Sold"] == "TRUE",
                "purchase_ok":     row["Can be Purchased"] == "TRUE",
                "uom_id":          uom_id,
                "uom_po_id":       uom_id,
            }
            prod_id = call(models, uid, "product.template", "create", [vals])
            ok(f"Producto creado: {ref} - {nombre} (id={prod_id})")
            creados += 1

    ok(f"Total productos nuevos importados: {creados}")


# ─── 3. IMPORTAR CLIENTES ─────────────────────────────────────────────────────
def importar_clientes(models, uid):
    titulo("3. Importando clientes desde CSV...")
    csv_path = BASE_DIR / "clientes.csv"
    creados  = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            nombre = row["Name"]
            email  = row["Email"]

            existing = call(models, uid, "res.partner", "search",
                            [[["email", "=", email]]])
            if existing:
                warn(f"Cliente ya existe: {nombre}")
                continue

            country_ids = call(models, uid, "res.country", "search",
                               [[["name", "=", row["Country"]]]])

            is_company = row["Company Type"] == "Company"
            vals = {
                "name":           nombre,
                "email":          email,
                "phone":          row["Phone"],
                "street":         row["Street"],
                "city":           row["City"],
                "zip":            row["Zip"],
                "country_id":     country_ids[0] if country_ids else False,
                "customer_rank":  int(row["Customer Rank"]),
                "is_company":     is_company,
                "type":           "contact",
            }
            partner_id = call(models, uid, "res.partner", "create", [vals])
            ok(f"Cliente creado: {nombre} (id={partner_id})")
            creados += 1

    ok(f"Total clientes nuevos importados: {creados}")


# ─── 4. IMPORTAR PROVEEDORES ──────────────────────────────────────────────────
def importar_proveedores(models, uid):
    titulo("4. Importando proveedores desde CSV...")
    csv_path = BASE_DIR / "proveedores.csv"
    creados  = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            nombre = row["Name"]
            email  = row["Email"]

            existing = call(models, uid, "res.partner", "search",
                            [[["email", "=", email], ["supplier_rank", ">", 0]]])
            if existing:
                warn(f"Proveedor ya existe: {nombre}")
                continue

            country_ids = call(models, uid, "res.country", "search",
                               [[["name", "=", row["Country"]]]])

            # Términos de pago
            term_map = {
                "Immediate":    "Immediate Payment",
                "15 days":      "15 days",
                "30 days":      "30 days",
                "45 days":      "45 days",
                "End of Month": "End of Following Month",
            }
            term_name = term_map.get(row["Payment Terms"], "30 days")
            term_ids  = call(models, uid, "account.payment.term", "search",
                             [[["name", "ilike", term_name]]])

            vals = {
                "name":          nombre,
                "email":         email,
                "phone":         row["Phone"],
                "street":        row["Street"],
                "city":          row["City"],
                "zip":           row["Zip"],
                "country_id":    country_ids[0] if country_ids else False,
                "supplier_rank": int(row["Supplier Rank"]),
                "is_company":    row["Company Type"] == "Company",
                "property_supplier_payment_term_id":
                    term_ids[0] if term_ids else False,
            }
            partner_id = call(models, uid, "res.partner", "create", [vals])
            ok(f"Proveedor creado: {nombre} (id={partner_id})")
            creados += 1

    ok(f"Total proveedores nuevos importados: {creados}")


# ─── 5. ÓRDENES DE COMPRA ─────────────────────────────────────────────────────
def crear_ordenes_compra(models, uid):
    titulo("5. Creando órdenes de compra...")

    # Obtener proveedores y productos
    proveedores = call(models, uid, "res.partner", "search_read",
                       [[["supplier_rank", ">", 0]]],
                       {"fields": ["id", "name"], "limit": 3})
    productos   = call(models, uid, "product.product", "search_read",
                       [[]], {"fields": ["id", "name", "uom_po_id"], "limit": 6})

    if not proveedores:
        warn("No hay proveedores, saltando órdenes de compra")
        return
    if not productos:
        warn("No hay productos, saltando órdenes de compra")
        return

    ordenes_data = [
        {
            "proveedor": proveedores[0]["id"],
            "productos": [
                {"product": productos[0]["id"], "qty": 10, "price": 3200.00},
                {"product": productos[1]["id"], "qty": 20, "price": 150.00},
            ]
        },
        {
            "proveedor": proveedores[1]["id"] if len(proveedores) > 1 else proveedores[0]["id"],
            "productos": [
                {"product": productos[2]["id"] if len(productos) > 2 else productos[0]["id"],
                 "qty": 15, "price": 400.00},
                {"product": productos[3]["id"] if len(productos) > 3 else productos[1]["id"],
                 "qty": 30, "price": 2200.00},
            ]
        },
    ]

    for orden in ordenes_data:
        uom_ids  = call(models, uid, "uom.uom", "search", [[["name", "=", "Units"]]])
        uom_id   = uom_ids[0] if uom_ids else False

        lineas = []
        for p in orden["productos"]:
            lineas.append((0, 0, {
                "product_id":    p["product"],
                "product_qty":   p["qty"],
                "price_unit":    p["price"],
                "product_uom":   uom_id,
                "date_planned":  "2026-04-20 00:00:00",
            }))

        po_id = call(models, uid, "purchase.order", "create", [{
            "partner_id":  orden["proveedor"],
            "order_line":  lineas,
            "date_order":  "2026-04-13 09:00:00",
        }])
        # Confirmar la orden
        call(models, uid, "purchase.order", "button_confirm", [[po_id]])
        po_name = call(models, uid, "purchase.order", "read",
                       [[po_id]], {"fields": ["name"]})[0]["name"]
        ok(f"Orden de compra creada y confirmada: {po_name} (id={po_id})")


# ─── 6. COTIZACIONES / PEDIDOS DE VENTA ───────────────────────────────────────
def crear_cotizaciones(models, uid):
    titulo("6. Creando cotizaciones y pedidos de venta...")

    clientes = call(models, uid, "res.partner", "search_read",
                    [[["customer_rank", ">", 0]]],
                    {"fields": ["id", "name"], "limit": 5})
    productos = call(models, uid, "product.product", "search_read",
                     [[]], {"fields": ["id", "name", "lst_price", "uom_id"], "limit": 8})

    if not clientes or not productos:
        warn("Faltan clientes o productos, saltando cotizaciones")
        return

    uom_ids = call(models, uid, "uom.uom", "search", [[["name", "=", "Units"]]])
    uom_id  = uom_ids[0] if uom_ids else False

    cotizaciones = [
        {
            "cliente": clientes[0]["id"],
            "estado": "sale",   # Confirmar como pedido
            "productos": [
                {"product": productos[0]["id"], "qty": 2,  "price": 4500.00},
                {"product": productos[1]["id"], "qty": 5,  "price": 250.00},
            ]
        },
        {
            "cliente": clientes[1]["id"] if len(clientes) > 1 else clientes[0]["id"],
            "estado": "draft",  # Dejar como cotización
            "productos": [
                {"product": productos[2]["id"] if len(productos) > 2 else productos[0]["id"],
                 "qty": 3, "price": 650.00},
                {"product": productos[3]["id"] if len(productos) > 3 else productos[1]["id"],
                 "qty": 1, "price": 3200.00},
            ]
        },
        {
            "cliente": clientes[2]["id"] if len(clientes) > 2 else clientes[0]["id"],
            "estado": "sale",
            "productos": [
                {"product": productos[4]["id"] if len(productos) > 4 else productos[0]["id"],
                 "qty": 4, "price": 1800.00},
            ]
        },
    ]

    for cot in cotizaciones:
        lineas = []
        for p in cot["productos"]:
            lineas.append((0, 0, {
                "product_id":    p["product"],
                "product_uom_qty": p["qty"],
                "price_unit":    p["price"],
            }))

        so_id = call(models, uid, "sale.order", "create", [{
            "partner_id":  cot["cliente"],
            "order_line":  lineas,
            "date_order":  "2026-04-13 10:00:00",
        }])

        if cot["estado"] == "sale":
            call(models, uid, "sale.order", "action_confirm", [[so_id]])
            so_name = call(models, uid, "sale.order", "read",
                           [[so_id]], {"fields": ["name"]})[0]["name"]
            ok(f"Pedido de venta confirmado: {so_name} (id={so_id})")
        else:
            so_name = call(models, uid, "sale.order", "read",
                           [[so_id]], {"fields": ["name"]})[0]["name"]
            ok(f"Cotización creada: {so_name} (id={so_id})")


# ─── 7. PIPELINE CRM ──────────────────────────────────────────────────────────
def configurar_pipeline_crm(models, uid):
    titulo("7. Configurando pipeline CRM...")

    # Etapas del pipeline
    etapas = [
        {"name": "Lead",        "sequence": 1},
        {"name": "Contactado",  "sequence": 2},
        {"name": "Negociación", "sequence": 3},
        {"name": "Ganado",      "sequence": 4, "is_won": True},
        {"name": "Perdido",     "sequence": 5},
    ]

    etapa_ids = {}
    for etapa in etapas:
        existing = call(models, uid, "crm.stage", "search",
                        [[["name", "=", etapa["name"]]]])
        if existing:
            etapa_ids[etapa["name"]] = existing[0]
            warn(f"Etapa CRM ya existe: {etapa['name']}")
            continue

        vals = {
            "name":     etapa["name"],
            "sequence": etapa["sequence"],
        }
        if etapa.get("is_won"):
            vals["is_won"] = True

        stage_id = call(models, uid, "crm.stage", "create", [vals])
        etapa_ids[etapa["name"]] = stage_id
        ok(f"Etapa creada: {etapa['name']} (id={stage_id})")

    # Obtener clientes para oportunidades
    clientes = call(models, uid, "res.partner", "search_read",
                    [[["customer_rank", ">", 0]]],
                    {"fields": ["id", "name"], "limit": 5})

    if not clientes:
        warn("No hay clientes, creando oportunidades con partners genéricos")
        clientes = call(models, uid, "res.partner", "search_read",
                        [[]], {"fields": ["id", "name"], "limit": 5})

    # Oportunidades distribuidas en todas las etapas
    oportunidades = [
        {
            "nombre":   "Venta equipos Tech Solutions",
            "cliente":  clientes[0]["id"],
            "etapa":    "Lead",
            "monto":    45000.00,
            "prob":     10.0,
        },
        {
            "nombre":   "Renovación equipos Innovatech",
            "cliente":  clientes[1]["id"] if len(clientes) > 1 else clientes[0]["id"],
            "etapa":    "Contactado",
            "monto":    32000.00,
            "prob":     30.0,
        },
        {
            "nombre":   "Mobiliario oficinas Grupo Maya",
            "cliente":  clientes[2]["id"] if len(clientes) > 2 else clientes[0]["id"],
            "etapa":    "Negociación",
            "monto":    85000.00,
            "prob":     60.0,
        },
        {
            "nombre":   "Contrato anual Servicios JM",
            "cliente":  clientes[3]["id"] if len(clientes) > 3 else clientes[0]["id"],
            "etapa":    "Ganado",
            "monto":    120000.00,
            "prob":     100.0,
        },
        {
            "nombre":   "Equipos Distribuidora Central",
            "cliente":  clientes[4]["id"] if len(clientes) > 4 else clientes[0]["id"],
            "etapa":    "Lead",
            "monto":    28000.00,
            "prob":     10.0,
        },
    ]

    for op in oportunidades:
        stage_id = etapa_ids.get(op["etapa"])
        if not stage_id:
            warn(f"No se encontró etapa: {op['etapa']}")
            continue

        opp_id = call(models, uid, "crm.lead", "create", [{
            "name":             op["nombre"],
            "partner_id":       op["cliente"],
            "stage_id":         stage_id,
            "expected_revenue": op["monto"],
            "type":             "opportunity",
            "date_deadline":    "2026-05-30",
        }])
        ok(f"Oportunidad creada: '{op['nombre']}' en etapa '{op['etapa']}' "
           f"(id={opp_id})")

    # Demostrar movimiento: mover el Lead a Contactado
    info("Moviendo 'Venta equipos Tech Solutions' de Lead → Contactado...")
    leads = call(models, uid, "crm.lead", "search",
                 [[["name", "=", "Venta equipos Tech Solutions"]]])
    if leads and etapa_ids.get("Contactado"):
        call(models, uid, "crm.lead", "write",
             [[leads[0]], {"stage_id": etapa_ids["Contactado"],
                           "probability": 30.0}])
        ok("Movimiento Lead → Contactado completado")


# ─── 8. EMAIL MARKETING ───────────────────────────────────────────────────────
def crear_email_marketing(models, uid):
    titulo("8. Configurando Email Marketing...")

    # Verificar si el módulo está instalado
    try:
        call(models, uid, "mailing.mailing", "search", [[]], )
    except Exception:
        warn("Módulo Email Marketing no disponible, saltando...")
        return

    plantillas = [
        {
            "name": "Promoción Especial - Equipos Tecnológicos",
            "subject": "¡Oferta exclusiva para ti! Hasta 30% de descuento",
            "body": """
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;
            background: #ffffff; border-radius: 8px; overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
  <!-- Header / Banner -->
  <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
              padding: 40px 30px; text-align: center;">
    <h1 style="color: #ffffff; margin: 0; font-size: 28px; font-weight: bold;">
      TechStore Guatemala
    </h1>
    <p style="color: #e8e8ff; margin: 10px 0 0; font-size: 16px;">
      Tu tienda de tecnología de confianza
    </p>
  </div>

  <!-- Banner Promocional -->
  <div style="background: #ff6b35; padding: 20px 30px; text-align: center;">
    <h2 style="color: #ffffff; margin: 0; font-size: 36px; font-weight: 900;">
      ¡30% DESCUENTO!
    </h2>
    <p style="color: #ffe0d0; margin: 5px 0 0; font-size: 16px;">
      En toda nuestra línea de computadoras y periféricos
    </p>
  </div>

  <!-- Cuerpo -->
  <div style="padding: 30px;">
    <p style="color: #333; font-size: 16px; line-height: 1.6;">
      Estimado cliente,
    </p>
    <p style="color: #333; font-size: 16px; line-height: 1.6;">
      Por tiempo limitado, tenemos una <strong>promoción especial</strong> diseñada
      exclusivamente para ti. Aprovecha descuentos de hasta el <strong>30%</strong>
      en nuestra selección de equipos tecnológicos de las mejores marcas.
    </p>

    <!-- Productos destacados -->
    <div style="background: #f8f9fa; border-radius: 8px; padding: 20px; margin: 20px 0;">
      <h3 style="color: #667eea; margin-top: 0;">Productos en oferta:</h3>
      <ul style="color: #555; line-height: 2;">
        <li>💻 Laptops Dell Inspiron — <s>Q4,500</s> <strong>Q3,150</strong></li>
        <li>🖥️ Monitores LED 24" — <s>Q3,200</s> <strong>Q2,240</strong></li>
        <li>🖱️ Mouse Inalámbrico Logitech — <s>Q250</s> <strong>Q175</strong></li>
        <li>⌨️ Teclado Mecánico RGB — <s>Q650</s> <strong>Q455</strong></li>
      </ul>
    </div>

    <!-- Call to action -->
    <div style="text-align: center; margin: 30px 0;">
      <a href="#" style="background: linear-gradient(135deg, #667eea, #764ba2);
                         color: white; padding: 15px 40px; border-radius: 30px;
                         text-decoration: none; font-size: 18px; font-weight: bold;
                         display: inline-block;">
        ¡COMPRAR AHORA!
      </a>
    </div>

    <p style="color: #888; font-size: 13px; text-align: center;">
      Oferta válida hasta el 30 de abril 2026. Sujeta a disponibilidad de stock.
    </p>
  </div>

  <!-- Footer -->
  <div style="background: #2d3748; padding: 20px 30px; text-align: center;">
    <p style="color: #a0aec0; font-size: 13px; margin: 0;">
      TechStore Guatemala | 15 Calle 10-30 Zona 10, Guatemala City<br>
      Tel: +502 2234-5678 | ventas@techstore.gt
    </p>
  </div>
</div>
""",
        },
        {
            "name": "Programa de Fidelización - Cliente VIP",
            "subject": "Gracias por tu lealtad — Beneficios exclusivos para ti",
            "body": """
<div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;
            background: #ffffff; border-radius: 8px; overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
  <!-- Header dorado -->
  <div style="background: linear-gradient(135deg, #f6d365 0%, #fda085 100%);
              padding: 40px 30px; text-align: center;">
    <div style="font-size: 50px; margin-bottom: 10px;">⭐</div>
    <h1 style="color: #5a3e1b; margin: 0; font-size: 28px; font-weight: bold;">
      TechStore Guatemala
    </h1>
    <p style="color: #7d5a2e; margin: 10px 0 0; font-size: 18px; font-weight: bold;">
      Programa Cliente VIP
    </p>
  </div>

  <!-- Banner fidelización -->
  <div style="background: #2d3748; padding: 20px 30px; text-align: center;">
    <h2 style="color: #f6d365; margin: 0; font-size: 24px;">
      🏆 ¡Eres parte de nuestra familia VIP!
    </h2>
  </div>

  <!-- Cuerpo -->
  <div style="padding: 30px;">
    <p style="color: #333; font-size: 16px; line-height: 1.6;">
      Estimado cliente fiel,
    </p>
    <p style="color: #333; font-size: 16px; line-height: 1.6;">
      En TechStore Guatemala valoramos profundamente tu preferencia y lealtad.
      Como parte de nuestro <strong>Programa de Fidelización VIP</strong>,
      hemos preparado beneficios especiales exclusivos para ti.
    </p>

    <!-- Beneficios -->
    <div style="margin: 20px 0;">
      <div style="background: #fff8e1; border-left: 4px solid #f6d365;
                  border-radius: 4px; padding: 15px; margin: 10px 0;">
        <strong style="color: #e65100;">🎁 Puntos dobles</strong>
        <p style="margin: 5px 0 0; color: #555; font-size: 14px;">
          Este mes acumula el doble de puntos en todas tus compras.
        </p>
      </div>
      <div style="background: #f3e5f5; border-left: 4px solid #9c27b0;
                  border-radius: 4px; padding: 15px; margin: 10px 0;">
        <strong style="color: #6a1b9a;">🚚 Envío gratis</strong>
        <p style="margin: 5px 0 0; color: #555; font-size: 14px;">
          Disfruta de envío gratuito en tu próximo pedido, sin monto mínimo.
        </p>
      </div>
      <div style="background: #e8f5e9; border-left: 4px solid #4caf50;
                  border-radius: 4px; padding: 15px; margin: 10px 0;">
        <strong style="color: #1b5e20;">💰 Descuento exclusivo 15%</strong>
        <p style="margin: 5px 0 0; color: #555; font-size: 14px;">
          Cupón de descuento exclusivo VIP válido hasta el 31 de mayo.
        </p>
      </div>
      <div style="background: #e3f2fd; border-left: 4px solid #2196f3;
                  border-radius: 4px; padding: 15px; margin: 10px 0;">
        <strong style="color: #0d47a1;">📱 Acceso anticipado</strong>
        <p style="margin: 5px 0 0; color: #555; font-size: 14px;">
          Sé el primero en conocer nuestros nuevos productos antes que nadie.
        </p>
      </div>
    </div>

    <!-- Código descuento -->
    <div style="background: #2d3748; border-radius: 8px; padding: 20px;
                text-align: center; margin: 20px 0;">
      <p style="color: #a0aec0; margin: 0 0 10px; font-size: 14px;">Tu cupón exclusivo VIP:</p>
      <div style="background: #f6d365; color: #2d3748; padding: 10px 30px;
                  border-radius: 5px; font-size: 24px; font-weight: 900;
                  letter-spacing: 5px; display: inline-block;">
        VIP-2026
      </div>
    </div>

    <!-- Call to action -->
    <div style="text-align: center; margin: 30px 0;">
      <a href="#" style="background: linear-gradient(135deg, #f6d365, #fda085);
                         color: #5a3e1b; padding: 15px 40px; border-radius: 30px;
                         text-decoration: none; font-size: 18px; font-weight: bold;
                         display: inline-block;">
        ¡CANJEAR MIS BENEFICIOS!
      </a>
    </div>
  </div>

  <!-- Footer -->
  <div style="background: #2d3748; padding: 20px 30px; text-align: center;">
    <p style="color: #a0aec0; font-size: 13px; margin: 0;">
      TechStore Guatemala | Programa VIP<br>
      contacto@techstore.gt | +502 2234-5678
    </p>
  </div>
</div>
""",
        },
    ]

    mailing_ids = []
    for plantilla in plantillas:
        # Buscar lista de contactos
        contact_list_ids = call(models, uid, "mailing.list", "search",
                                [[["name", "ilike", "cliente"]]])
        if not contact_list_ids:
            # Crear lista de contactos
            list_id = call(models, uid, "mailing.list", "create",
                           [{"name": "Clientes TechStore", "is_public": True}])
            contact_list_ids = [list_id]
            ok(f"Lista de contactos creada (id={list_id})")

        mailing_id = call(models, uid, "mailing.mailing", "create", [{
            "subject":        plantilla["subject"],
            "email_from":     "marketing@techstore.gt",
            "mailing_model_id": call(models, uid, "ir.model", "search",
                                     [[["model", "=", "res.partner"]]])[0],
            "body_html":      plantilla["body"],
            "state":          "draft",
            "mailing_domain": "[('customer_rank', '>', 0)]",
        }])
        mailing_ids.append(mailing_id)
        ok(f"Plantilla de email creada: '{plantilla['name']}' (id={mailing_id})")

    return mailing_ids


# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    print(f"""
{CYAN}╔══════════════════════════════════════════════════════════╗
║    AUTOMATIZACIÓN ODOO 17 — PROYECTO GERENCIALES USAC    ║
║                     Cadena de Suministros + CRM          ║
╚══════════════════════════════════════════════════════════╝{RESET}
""")

    uid, models = conectar()

    # Cadena de suministros
    cat_map = crear_categorias(models, uid)
    importar_productos(models, uid, cat_map)
    importar_clientes(models, uid)
    importar_proveedores(models, uid)
    crear_ordenes_compra(models, uid)
    crear_cotizaciones(models, uid)

    # CRM
    configurar_pipeline_crm(models, uid)
    crear_email_marketing(models, uid)

    titulo("PROCESO COMPLETADO")
    ok("Todos los datos han sido cargados en Odoo.")
    print(f"""
{CYAN}Accede a Odoo en:{RESET} http://localhost:8069
{CYAN}Verifica:{RESET}
  • Inventario → Productos
  • Inventario → Contactos (Clientes y Proveedores)
  • Compras → Órdenes de Compra
  • Ventas → Pedidos y Cotizaciones
  • CRM → Pipeline
  • Email Marketing → Mailings
""")


if __name__ == "__main__":
    main()
