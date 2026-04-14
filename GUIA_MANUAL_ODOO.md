# Guía Manual de Usuario — Odoo 17
## Proyecto Gerenciales | Facultad de Ingeniería, USAC

---

## SETUP RÁPIDO (desde cero)

Para levantar todo el proyecto en una sola línea:

```bash
./setup.sh
```

El script hace todo automáticamente:
1. Inicia los contenedores Docker (`docker compose up -d`)
2. Espera a que PostgreSQL y Odoo estén listos
3. Crea la base de datos `admin` si no existe
4. Autentica el usuario administrador
5. Ejecuta el seeder con todos los datos del proyecto

**Acceso después del setup:**
- URL: http://localhost:8069
- Usuario: `admin` / Contraseña: `admin`

> Si ya tienes los contenedores corriendo y solo quieres recargar los datos, ejecuta directamente:
> ```bash
> python3 scripts/odoo_automatizacion.py
> ```

---

## ESTADO DE AUTOMATIZACIÓN

El script `scripts/odoo_automatizacion.py` ya cargó automáticamente:

| Módulo | Registros creados |
|--------|-------------------|
| Categorías de productos | 13 categorías |
| Productos | 15 productos (PROD-001 al PROD-015) |
| Clientes | 13 clientes |
| Proveedores | 8 proveedores |
| Órdenes de compra | P00001–P00004 (confirmadas) |
| Pedidos/Cotizaciones | S00034–S00039 |
| Etapas CRM | Lead, Contactado, Negociación, Ganado, Perdido |
| Oportunidades CRM | 5 oportunidades distribuidas |
| Plantillas Email Marketing | 2 plantillas HTML completas |

---

## PARTE 1 — CADENA DE SUMINISTROS

### 1.1 Importación masiva desde Excel/CSV

#### Ruta: Inventario → Productos → Productos → Importar

**Pasos:**
1. Ve a **Inventario** en el menú principal
2. Clic en **Productos** → **Productos**
3. Botón **Nuevo** (arriba a la izquierda) → busca el ícono ⚙ o el menú **Acción** → **Importar registros**
4. Clic **Subir archivo** → selecciona `importacion/productos.csv`
5. Odoo detecta automáticamente las columnas. Verifica que:
   - `Internal Reference` → Referencia interna
   - `Name` → Nombre del producto
   - `Sales Price` → Precio de venta
   - `Cost` → Coste
   - `Category` → Categoría interna
6. Clic **Importar** (botón azul)

**Confirmación en pantalla:**
- Mensaje verde: "X registros importados exitosamente"
- Los productos aparecen en la lista con sus códigos PROD-001 a PROD-015

**Errores comunes:**
| Error | Causa | Solución |
|-------|-------|---------|
| "Columna no mapeada" | Nombre de columna diferente | Mapear manualmente con el desplegable |
| "Valor inválido en Categoría" | La categoría no existe | Crear primero las categorías o dejar el campo vacío |
| "Referencia duplicada" | El producto ya existe | Usar la opción "Actualizar" en lugar de "Importar" |

**Capturas de pantalla a tomar:**
- [ ] Pantalla de mapeo de columnas antes de importar
- [ ] Mensaje de confirmación de importación exitosa
- [ ] Vista lista con los 15 productos importados

---

#### Ruta para Clientes: Inventario → Contactos → Clientes → Importar
#### Ruta para Proveedores: Compras → Órdenes → Proveedores → Importar

Los archivos CSV están en la carpeta `importacion/`:
- `productos.csv` — 15 productos tecnológicos
- `clientes.csv` — 13 clientes (empresas e individuales)
- `proveedores.csv` — 8 proveedores con condiciones de pago

---

### 1.2 Carga manual de registros adicionales

#### Agregar producto manualmente

**Ruta:** Inventario → Productos → Productos → Nuevo

**Pasos:**
1. Clic **Nuevo** (botón azul, arriba izquierda)
2. Completa los campos:
   - **Nombre del producto:** Laptop HP ProBook 450 G10
   - **Referencia interna:** PROD-016
   - **Tipo de producto:** Producto almacenable
   - **Precio de venta:** Q5,800.00
   - **Coste:** Q4,100.00
3. Pestaña **Compras:** Agrega proveedor HP Guatemala, precio Q4,100
4. Pestaña **Inventario:** Verifica "Rutas" → activa "Almacenar"
5. Clic **Guardar** (ícono nube o navegar fuera del registro)
6. Para registrar stock inicial: Botón **Actualizar cantidad** → ingresa 12 unidades → **Aplicar todo**

**Confirmación:**
- El producto aparece en la lista con estado "En stock: 12"
- La referencia PROD-016 aparece en la barra de búsqueda

**Capturas a tomar:**
- [ ] Formulario del producto recién creado (antes de guardar)
- [ ] Confirmación de stock inicial actualizado
- [ ] Vista del producto en la lista de inventario

---

#### Agregar cliente manualmente

**Ruta:** Ventas → Pedidos → Clientes → Nuevo (o Inventario → Contactos)

**Pasos:**
1. Clic **Nuevo**
2. Selecciona tipo: **Empresa** o **Particular**
3. Nombre: Universidad de San Carlos de Guatemala
4. Correo: compras@usac.edu.gt
5. Teléfono: +502 2418-8000
6. Dirección: Ciudad Universitaria, Zona 12, Guatemala
7. Pestaña **Ventas y Compras** → activa **Cliente**
8. **Guardar**

**Capturas a tomar:**
- [ ] Formulario del cliente completo
- [ ] Vista del contacto guardado con tipo "Cliente"

---

### 1.3 Órdenes de Compra

#### Ruta: Compras → Pedidos → Órdenes de compra → Nuevo

**El script ya creó P00001–P00004. Para crear una adicional:**

**Pasos:**
1. Compras → Pedidos → **Órdenes de compra**
2. Clic **Nuevo**
3. **Proveedor:** selecciona "Dell Technologies GT"
4. **Fecha del pedido:** 13/04/2026
5. Sección **Líneas del pedido** → Clic **Agregar un producto**:
   - Producto: Laptop Dell Inspiron 15
   - Cantidad: 5
   - Precio unitario: Q3,200.00
6. Clic **Confirmar pedido** (botón azul)
7. Estado cambia a: **Pedido de compra**
8. Para recibir mercancía: Clic **Recibir productos** → Validar

**Verificación en inventario:**
- Inventario → Productos → busca "Laptop Dell Inspiron 15"
- Stock disponible aumentó en 5 unidades

**Confirmación en pantalla:**
- La orden muestra estado "Pedido de compra" (verde)
- Al validar recepción: aparece movimiento de inventario en el historial del producto

**Errores comunes:**
| Error | Causa | Solución |
|-------|-------|---------|
| "No se puede confirmar" | Falta precio unitario | Ingresar precio en la línea del pedido |
| "Proveedor no encontrado" | No existe en el sistema | Crear el proveedor primero desde Compras → Proveedores |
| Stock no actualiza | Falta validar la recepción | Ir a la recepción pendiente y hacer clic en "Validar" |

**Capturas a tomar:**
- [ ] Orden de compra confirmada (estado "Pedido de compra")
- [ ] Pantalla de recepción de productos antes de validar
- [ ] Vista del producto en inventario con stock actualizado
- [ ] Lista de todas las órdenes P00001–P00005

---

### 1.4 Flujo de Cotización a Pedido de Venta

#### Ruta: Ventas → Pedidos → Cotizaciones → Nuevo

**El script ya creó S00034–S00039. Para crear el flujo completo manualmente:**

**Paso 1 — Crear cotización:**
1. Ventas → Pedidos → **Cotizaciones** → **Nuevo**
2. **Cliente:** Tech Solutions S.A.
3. **Fecha de vencimiento:** 30/04/2026
4. Agrega productos:
   - Monitor LED 24 pulgadas × 3 = Q9,600.00
   - Mouse Inalámbrico Logitech × 6 = Q1,500.00
5. Verifica **Subtotal:** Q11,100.00
6. **Guardar** — Estado: **Cotización**

**Paso 2 — Enviar cotización al cliente:**
1. Clic **Enviar por correo electrónico**
2. Revisa el asunto y cuerpo del correo
3. Clic **Enviar** — Estado cambia a: **Cotización enviada**

**Paso 3 — Confirmar como pedido:**
1. Clic **Confirmar** (botón azul)
2. Estado cambia a: **Pedido de venta**
3. Se genera automáticamente una orden de entrega

**Paso 4 — Facturar:**
1. Clic **Crear factura**
2. Tipo: Factura regular
3. **Confirmar** la factura
4. **Registrar pago** cuando el cliente pague

**Confirmación en pantalla:**
- Cotización: estado gris "Cotización"
- Cotización enviada: estado azul "Cotización enviada"
- Confirmado: estado verde "Pedido de venta"
- Número de orden cambia de formato S000XX

**Errores comunes:**
| Error | Causa | Solución |
|-------|-------|---------|
| "Sin stock disponible" | Inventario agotado | Crear orden de compra primero |
| "Correo no enviado" | SMTP no configurado | En Ajustes → Correo electrónico → Servidores de correo saliente |
| No aparece botón Confirmar | Usuario sin permisos | Ajustes → Usuarios → asignar rol Ventas |

**Capturas a tomar:**
- [ ] Cotización en estado "Cotización" (formulario completo con productos)
- [ ] Pantalla de envío de correo
- [ ] Pedido confirmado con estado "Pedido de venta"
- [ ] Orden de entrega generada automáticamente
- [ ] Factura creada

---

### 1.5 Reporte de Inventario

#### Ruta: Inventario → Reportes → Ubicaciones (o Análisis de inventario)

**Reporte de existencias actuales:**
1. Inventario → **Reportes** → **Inventario al día**
2. Muestra: Producto | Ubicación | A mano | Previsto
3. Filtrar por categoría: Botón **Filtros** → Por categoría
4. Exportar: **Acción** → **Exportar** → formato XLSX

**Reporte de órdenes pendientes:**
1. Compras → **Reportes** → **Estadísticas de compras**
2. Filtrar: Estado = "Pedido de compra" (confirmadas, no recibidas)

**Configurar alerta de stock bajo:**
1. Inventario → Configuración → **Ajustes**
2. Sección "Reglas de reordenamiento" → Activar **Rutas**
3. Inventario → Operaciones → **Reglas de reordenamiento** → **Nuevo**:
   - Producto: Laptop Dell Inspiron 15
   - Cantidad mínima: 5
   - Cantidad máxima: 30
   - Ruta: Comprar
4. Clic **Guardar**
5. Cuando el stock baje de 5, Odoo genera automáticamente una solicitud de compra

**Capturas a tomar:**
- [ ] Reporte de inventario con todos los productos y cantidades
- [ ] Filtro aplicado por categoría
- [ ] Configuración de regla de reordenamiento para stock bajo
- [ ] Alerta/notificación de stock bajo (si aplica)

---

## PARTE 2 — CRM MARKETING (EMAIL)

### 2.1 Plantillas de Correo Electrónico

**El script ya creó las 2 plantillas. Para verificarlas y editarlas:**

#### Ruta: Email Marketing → Mailings

**Pasos:**
1. En el menú principal clic **Email Marketing**
2. Verás las 2 plantillas ya creadas:
   - "Promoción Especial - Equipos Tecnológicos"
   - "Programa de Fidelización - Cliente VIP"
3. Clic en cualquiera para editar

**Para crear una plantilla manualmente desde cero:**

**Ruta:** Email Marketing → Nuevo

1. Email Marketing → **Nuevo**
2. **Asunto:** ¡Oferta exclusiva para ti! Hasta 30% de descuento
3. **De:** marketing@techstore.gt
4. **Destinatarios:** Contacto → Dominio: `[('customer_rank', '>', 0)]`
5. En el editor de contenido:
   - Pestaña **Diseño** → elige una plantilla base
   - Arrastra bloques: **Imagen** (para logo/banner), **Texto**, **Botón**
   - **Logo:** sube desde Archivo → tu logo de empresa
   - **Banner:** bloque de imagen de ancho completo con color de fondo
   - **Cuerpo:** texto con la oferta y condiciones
   - **Botón CTA:** "¡COMPRAR AHORA!" enlazado al sitio web
6. Clic **Guardar**

**Estructura requerida de cada plantilla:**
```
┌─────────────────────────────────────┐
│         LOGO DE LA EMPRESA          │  ← Imagen 200px alto
├─────────────────────────────────────┤
│    BANNER PROMOCIONAL (color)       │  ← Fondo de color, texto blanco
├─────────────────────────────────────┤
│  Imagen representativa del tema     │  ← 600px ancho
├─────────────────────────────────────┤
│  Texto del mensaje con detalles     │  ← Párrafos descriptivos
├─────────────────────────────────────┤
│       [ BOTÓN DE ACCIÓN ]           │  ← Botón grande y visible
├─────────────────────────────────────┤
│  Footer: datos de contacto          │  ← Fondo oscuro
└─────────────────────────────────────┘
```

**Capturas a tomar:**
- [ ] Vista previa de la plantilla "Promoción Especial" (modo preview)
- [ ] Vista previa de la plantilla "Fidelización" (modo preview)
- [ ] Editor mostrando los bloques: logo, banner, imagen, texto, botón
- [ ] Lista de mailings con las 2 plantillas

---

### 2.2 Configurar Campaña con Segmentación

#### Ruta: Email Marketing → Nuevo

**Pasos para crear la campaña:**

1. Email Marketing → **Nuevo** (o editar la plantilla ya creada)
2. Nombre de la campaña: **"Campaña Promoción Abril 2026"**
3. **Asunto:** ¡Oferta exclusiva para ti! Hasta 30% de descuento
4. **Destinatarios:** selecciona **Contacto** en el desplegable
5. **Segmentación (Filtros):** Clic en **Agregar filtro**:
   - Regla 1: `Es cliente` → `es` → `verdadero` (customer_rank > 0)
   - Regla 2: `País` → `es` → `Guatemala`
   - Operador: **Todos** (AND)
6. Verás el contador: "X contactos" — esto muestra cuántos recibirán el correo
7. Selecciona la plantilla: clic en el contenido de la primera plantilla HTML
8. Pestaña **Ajustes** (si existe) → activa seguimiento de aperturas y clics

**Capturas a tomar:**
- [ ] Configuración de la campaña con los filtros de segmentación activos
- [ ] Contador mostrando número de destinatarios segmentados
- [ ] Vista previa del correo en modo escritorio y móvil

---

### 2.3 Ejecutar el Envío de la Campaña

**Pasos:**
1. Con la campaña configurada, clic **Enviar** (botón verde)
2. Aparece ventana de confirmación: "¿Enviar a X contactos?"
3. Clic **Enviar ahora** — el sistema procesa los envíos

**Para programar envío futuro:**
1. En lugar de "Enviar", clic en la flecha ▼ junto al botón
2. Selecciona **Programar**
3. Elige fecha y hora: 14/04/2026 09:00
4. Clic **Programar**

**Monitoreo del envío:**
- Email Marketing → tu campaña → pestaña **Estadísticas**:
  - Enviados: número total
  - Entregados: % recibidos
  - Abiertos: % con apertura registrada
  - Clics: % de clics en enlaces

**Errores comunes:**
| Error | Causa | Solución |
|-------|-------|---------|
| "0 destinatarios" | Filtro muy restrictivo | Ampliar los criterios de segmentación |
| "Error de envío" | SMTP no configurado | Ajustes → Correo saliente → configurar Gmail/SMTP |
| Correos en spam | Sin autenticación SPF/DKIM | Configurar registros DNS del dominio |
| "Sin créditos" | En Odoo.com | No aplica en instancia local/propia |

**Capturas a tomar:**
- [ ] Botón "Enviar" antes de ejecutar
- [ ] Ventana de confirmación con número de destinatarios
- [ ] Estado "Enviado" de la campaña (barra de progreso verde)
- [ ] Estadísticas post-envío (enviados, abiertos, clics)

---

## PARTE 3 — PIPELINE DE VENTAS CRM

### 3.1 Configuración del Tablero Kanban

**El script ya creó las 5 etapas y 5 oportunidades. Para verificar:**

#### Ruta: CRM → Pipeline

**Pasos para verificar la configuración:**
1. Clic en **CRM** en el menú principal
2. El tablero Kanban aparece automáticamente
3. Debes ver las columnas (de izquierda a derecha):
   - Lead → Contactado → Negociación → Ganado → Perdido

**Para ajustar etapas manualmente:**
1. CRM → **Configuración** → **Etapas**
2. Desde aquí puedes reordenar, editar nombres y probabilidades

**Agregar etapa desde el Kanban:**
1. En el tablero, desplázate al final de las columnas
2. Clic en **+ Agregar una etapa**
3. Escribe el nombre y presiona Enter

**Capturas a tomar:**
- [ ] Vista Kanban completa con todas las columnas visibles
- [ ] Vista lista de etapas en Configuración → Etapas

---

### 3.2 Clientes Ficticios en el Pipeline

**El script ya creó estas 5 oportunidades:**

| Oportunidad | Cliente | Etapa actual | Monto |
|-------------|---------|--------------|-------|
| Venta equipos Tech Solutions | Tech Solutions S.A. | Contactado | Q45,000 |
| Renovación equipos Innovatech | Corporación Innovatech | Contactado | Q32,000 |
| Mobiliario oficinas Grupo Maya | Grupo Empresarial Maya | Negociación | Q85,000 |
| Contrato anual Servicios JM | Servicios Profesionales JM | Ganado | Q120,000 |
| Equipos Distribuidora Central | Distribuidora Central GT | Lead | Q28,000 |

**Para agregar una oportunidad manualmente:**
1. CRM → **Pipeline** → **Nuevo** (o clic **+** en cualquier columna del Kanban)
2. Nombre: "Equipos para nueva sucursal María López"
3. Cliente: María López Ramírez
4. Monto esperado: Q15,000
5. Fecha límite: 15/05/2026
6. **Agregar**

---

### 3.3 Movimiento de Cliente por las Etapas

**El script ya movió "Venta equipos Tech Solutions" de Lead → Contactado.**

**Para hacer el movimiento completo manualmente (demostración):**

#### Método 1 — Arrastrar tarjeta en Kanban (recomendado para capturas)

1. CRM → **Pipeline** (vista Kanban)
2. Localiza la tarjeta "Equipos Distribuidora Central" (en Lead)
3. **Clic y arrastra** la tarjeta hacia la columna "Contactado"
4. Suelta — la tarjeta se mueve y guarda automáticamente
5. Repite: arrastra de "Contactado" → "Negociación"
6. Arrastra de "Negociación" → "Ganado"

**Al mover a "Ganado":** Odoo muestra un popup de confirmación con confeti 🎉. Clic **Marcar como ganado**.

**Al mover a "Perdido":** Aparece un diálogo pidiendo la razón de pérdida. Selecciona una razón → **Enviar**.

#### Método 2 — Desde el formulario de la oportunidad

1. Clic en cualquier tarjeta del Kanban para abrirla
2. En la parte superior: barra de estado con las etapas: `Lead > Contactado > Negociación > Ganado`
3. Clic en la etapa destino para mover directamente
4. El estado cambia en tiempo real

**Historial de movimientos:**
- En la oportunidad → sección **Historial** (chatter inferior)
- Cada cambio de etapa queda registrado con fecha, hora y usuario

**Capturas a tomar (secuencia completa):**
- [ ] Kanban con todas las oportunidades en sus etapas iniciales (panorámica)
- [ ] Tarjeta siendo arrastrada entre columnas (durante el movimiento)
- [ ] Tarjeta en la columna "Contactado" después del movimiento
- [ ] Tarjeta en "Negociación"
- [ ] Pop-up de confirmación al marcar como "Ganado"
- [ ] Kanban final con la oportunidad en "Ganado" (vista con confeti si es posible)
- [ ] Chatter/historial de la oportunidad mostrando todos los movimientos
- [ ] Vista resumida del pipeline con valores totales por etapa

---

## RESUMEN DE CAPTURAS PARA EL MANUAL

### Sección 1 — Cadena de Suministros
| # | Captura | Dónde tomarla |
|---|---------|---------------|
| 1 | Pantalla de mapeo CSV | Inventario → Productos → Importar |
| 2 | Confirmación de importación | Mensaje verde post-importación |
| 3 | Lista de 15 productos | Inventario → Productos |
| 4 | Formulario producto manual | Nuevo producto PROD-016 |
| 5 | Stock inicial actualizado | Botón "Actualizar cantidad" |
| 6 | Orden de compra P00005 confirmada | Compras → Órdenes |
| 7 | Recepción de productos | Botón "Recibir productos" |
| 8 | Cotización S000XX completa | Ventas → Cotizaciones |
| 9 | Pedido de venta confirmado | Estado "Pedido de venta" verde |
| 10 | Reporte de inventario | Inventario → Reportes |
| 11 | Regla de stock bajo | Configuración de reordenamiento |

### Sección 2 — Email Marketing
| # | Captura | Dónde tomarla |
|---|---------|---------------|
| 12 | Plantilla Promoción (preview) | Email Marketing → Mailings → preview |
| 13 | Plantilla Fidelización (preview) | Email Marketing → Mailings → preview |
| 14 | Editor con bloques (logo, banner) | Editor de la plantilla |
| 15 | Segmentación de campaña con filtros | Configuración de campaña |
| 16 | Confirmación de envío | Pop-up "¿Enviar a X contactos?" |
| 17 | Estadísticas post-envío | Pestaña Estadísticas |

### Sección 3 — CRM Pipeline
| # | Captura | Dónde tomarla |
|---|---------|---------------|
| 18 | Kanban inicial con 5 etapas | CRM → Pipeline |
| 19 | Lista de etapas configuradas | CRM → Configuración → Etapas |
| 20 | Formulario de oportunidad | Una tarjeta abierta |
| 21 | Arrastre de tarjeta | Durante el movimiento |
| 22 | Kanban con movimientos realizados | Vista panorámica del pipeline |
| 23 | Pop-up "Ganado" con confirmación | Al mover a etapa Ganado |
| 24 | Historial de movimientos | Chatter de la oportunidad |

---

## RUTAS RÁPIDAS DE REFERENCIA

```
INVENTARIO
├── Productos → Productos            (lista y creación de productos)
├── Productos → Categorías           (árbol de categorías)
├── Operaciones → Recepciones        (recepciones de compras)
├── Reportes → Inventario al día     (stock actual)
└── Configuración → Reglas reponer   (alertas stock bajo)

COMPRAS
├── Pedidos → Órdenes de compra      (RFQ y PO)
├── Pedidos → Proveedores            (gestión proveedores)
└── Reportes → Estadísticas compras  (análisis)

VENTAS
├── Pedidos → Cotizaciones           (presupuestos)
├── Pedidos → Pedidos                (pedidos confirmados)
└── Pedidos → Clientes               (gestión clientes)

CRM
├── Pipeline                         (Kanban oportunidades)
├── Mis actividades                  (tareas pendientes)
└── Configuración → Etapas           (gestión de etapas)

EMAIL MARKETING
├── Mailings                         (lista de campañas)
└── Listas de contactos              (segmentos)
```
