"""Herramienta interactiva para generar presupuestos de jardinería.

Este script está pensado para ejecutarse en Pydroid o en cualquier
intérprete estándar de Python 3. Permite ingresar los datos básicos de un
cliente y añadir los conceptos (servicios, materiales, etc.) que forman el
presupuesto, calculando automáticamente subtotales, impuestos y descuentos.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import List


@dataclass
class Concepto:
    """Representa una línea del presupuesto."""

    descripcion: str
    tipo: str
    unidad: str
    cantidad: float
    precio_unitario: float

    @property
    def subtotal(self) -> float:
        return self.cantidad * self.precio_unitario


TIPOS_CONCEPTO = {
    "1": "Servicio",
    "2": "Material",
    "3": "Otro",
}


def solicitar_texto(mensaje: str, obligatorio: bool = True, valor_defecto: str | None = None) -> str:
    """Solicita un texto al usuario, validando campos obligatorios."""

    while True:
        complemento = f" [{valor_defecto}]" if valor_defecto else ""
        respuesta = input(f"{mensaje}{complemento}: ").strip()
        if not respuesta and valor_defecto:
            return valor_defecto
        if respuesta:
            return respuesta
        if not obligatorio:
            return ""
        print("⚠️  Este campo es obligatorio. Intenta nuevamente.")


def solicitar_float(mensaje: str, minimo: float | None = None) -> float:
    """Solicita un número decimal y valida su formato."""

    while True:
        respuesta = input(f"{mensaje}: ").strip().replace(",", ".")
        try:
            valor = float(respuesta)
        except ValueError:
            print("⚠️  Ingresa un número válido, por ejemplo 12.5")
            continue
        if minimo is not None and valor < minimo:
            print(f"⚠️  El valor debe ser mayor o igual a {minimo}.")
            continue
        return valor


def solicitar_opcion(mensaje: str, opciones: dict[str, str]) -> str:
    """Permite elegir una opción de un diccionario."""

    while True:
        print(mensaje)
        for clave, etiqueta in opciones.items():
            print(f"  {clave}. {etiqueta}")
        seleccion = input("Selecciona una opción: ").strip()
        if seleccion in opciones:
            return opciones[seleccion]
        print("⚠️  Opción no válida. Intenta nuevamente.")


def solicitar_conceptos() -> List[Concepto]:
    """Solicita los conceptos que formarán parte del presupuesto."""

    conceptos: List[Concepto] = []
    print("\nIngresa los conceptos del presupuesto. Deja la descripción vacía para terminar.")
    while True:
        descripcion = input("Descripción del concepto (Enter para finalizar): ").strip()
        if not descripcion:
            if conceptos:
                break
            print("Debes registrar al menos un concepto para generar el presupuesto.")
            continue
        tipo = solicitar_opcion("Selecciona el tipo de concepto", TIPOS_CONCEPTO)
        unidad = solicitar_texto("Unidad de medida (por ejemplo m², horas, unidades)", obligatorio=False, valor_defecto="unidad")
        cantidad = solicitar_float("Cantidad", minimo=0)
        precio_unitario = solicitar_float("Precio unitario", minimo=0)
        concepto = Concepto(descripcion, tipo, unidad, cantidad, precio_unitario)
        conceptos.append(concepto)
        print(f"Concepto agregado: {concepto.descripcion} - Subtotal ${concepto.subtotal:,.2f}\n")
    return conceptos


def calcular_totales(conceptos: List[Concepto], descuento_pct: float, impuesto_pct: float) -> dict[str, float]:
    total_bruto = sum(c.subtotal for c in conceptos)
    descuento = total_bruto * descuento_pct / 100
    base_imponible = total_bruto - descuento
    impuestos = base_imponible * impuesto_pct / 100
    total_final = base_imponible + impuestos
    return {
        "total_bruto": total_bruto,
        "descuento": descuento,
        "base_imponible": base_imponible,
        "impuestos": impuestos,
        "total_final": total_final,
    }


def formatear_conceptos(conceptos: List[Concepto]) -> str:
    """Genera una tabla con los conceptos del presupuesto."""

    if not conceptos:
        return "(Sin conceptos)"

    ancho_desc = max(len("Descripción"), *(len(c.descripcion) for c in conceptos))
    ancho_tipo = max(len("Tipo"), *(len(c.tipo) for c in conceptos))
    ancho_unidad = max(len("Unidad"), *(len(c.unidad) for c in conceptos))

    encabezado = f"Descripción".ljust(ancho_desc)
    encabezado += " | " + f"Tipo".ljust(ancho_tipo)
    encabezado += " | " + f"Unidad".ljust(ancho_unidad)
    encabezado += " | Cantidad | P. Unitario | Subtotal"
    separador = "-" * len(encabezado)

    filas = [encabezado, separador]
    for concepto in conceptos:
        fila = concepto.descripcion.ljust(ancho_desc)
        fila += " | " + concepto.tipo.ljust(ancho_tipo)
        fila += " | " + concepto.unidad.ljust(ancho_unidad)
        fila += f" | {concepto.cantidad:8.2f} | ${concepto.precio_unitario:10.2f} | ${concepto.subtotal:10.2f}"
        filas.append(fila)
    return "\n".join(filas)


def guardar_presupuesto(nombre_archivo: str, contenido: str) -> Path:
    """Guarda el presupuesto en un archivo de texto y devuelve su ruta."""

    ruta = Path(nombre_archivo).expanduser().resolve()
    with ruta.open("w", encoding="utf-8") as archivo:
        archivo.write(contenido)
    return ruta


def generar_documento(datos_cliente: dict[str, str], conceptos: List[Concepto], totales: dict[str, float],
                      notas: str, anticipo: float) -> str:
    """Construye el texto final del presupuesto."""

    lineas = [
        "EMPRESA DE JARDINERÍA - PRESUPUESTO",
        "=" * 40,
        f"Fecha: {datos_cliente['fecha']}",
        f"Cliente: {datos_cliente['cliente']}",
    ]
    if datos_cliente.get("direccion"):
        lineas.append(f"Dirección: {datos_cliente['direccion']}")
    if datos_cliente.get("telefono"):
        lineas.append(f"Teléfono: {datos_cliente['telefono']}")
    if datos_cliente.get("email"):
        lineas.append(f"Email: {datos_cliente['email']}")
    if datos_cliente.get("proyecto"):
        lineas.append(f"Proyecto/Ubicación: {datos_cliente['proyecto']}")

    lineas.extend([
        "",
        "CONCEPTOS",
        "-" * 40,
        formatear_conceptos(conceptos),
        "",
        "RESUMEN ECONÓMICO",
        "-" * 40,
        f"Total bruto: ${totales['total_bruto']:,.2f}",
        f"Descuento: -${totales['descuento']:,.2f}",
        f"Base imponible: ${totales['base_imponible']:,.2f}",
        f"Impuestos: +${totales['impuestos']:,.2f}",
        f"TOTAL PRESUPUESTADO: ${totales['total_final']:,.2f}",
    ])

    if anticipo:
        pendiente = totales['total_final'] - anticipo
        lineas.append(f"Anticipo/Seña: -${anticipo:,.2f}")
        lineas.append(f"Saldo pendiente: ${pendiente:,.2f}")

    if notas:
        lineas.extend([
            "",
            "NOTAS Y CONDICIONES",
            "-" * 40,
            notas,
        ])

    lineas.append("\nMuchas gracias por su confianza.")
    return "\n".join(lineas)


def main() -> None:
    print("Bienvenido/a al generador de presupuestos de jardinería\n")
    cliente = solicitar_texto("Nombre del cliente")
    proyecto = solicitar_texto("Nombre del proyecto o dirección", obligatorio=False)
    direccion = solicitar_texto("Dirección de contacto", obligatorio=False)
    telefono = solicitar_texto("Teléfono", obligatorio=False)
    email = solicitar_texto("Correo electrónico", obligatorio=False)
    fecha_presupuesto = solicitar_texto("Fecha del presupuesto", valor_defecto=str(date.today()))

    conceptos = solicitar_conceptos()

    descuento_pct = solicitar_float("Porcentaje de descuento a aplicar (0 si no hay)", minimo=0)
    impuesto_pct = solicitar_float("Porcentaje de impuestos (IVA u otros)", minimo=0)
    anticipo = solicitar_float("Anticipo/seña acordada (0 si no aplica)", minimo=0)
    notas = solicitar_texto("Notas y condiciones (opcional)", obligatorio=False)

    datos_cliente = {
        "cliente": cliente,
        "proyecto": proyecto,
        "direccion": direccion,
        "telefono": telefono,
        "email": email,
        "fecha": fecha_presupuesto,
    }

    totales = calcular_totales(conceptos, descuento_pct, impuesto_pct)

    documento = generar_documento(datos_cliente, conceptos, totales, notas, anticipo)

    print("\n" + "=" * 60)
    print(documento)
    print("=" * 60 + "\n")

    guardar = input("¿Deseas guardar el presupuesto en un archivo de texto? (s/n): ").strip().lower()
    if guardar == "s":
        nombre_base = f"presupuesto_{cliente.replace(' ', '_').lower()}_{fecha_presupuesto}".replace("/", "-")
        nombre_archivo = solicitar_texto("Nombre del archivo", valor_defecto=f"{nombre_base}.txt")
        ruta = guardar_presupuesto(nombre_archivo, documento)
        print(f"Presupuesto guardado en: {ruta}")
    else:
        print("Presupuesto no guardado. Puedes copiar y pegar la información si lo deseas.")


if __name__ == "__main__":
    main()
