/* The count report: WhatsApp text and CSV download */
function build_report_text() {
  const date = new Date().toLocaleDateString("es-CO", { day: "2-digit", month: "2-digit", year: "numeric" });
  const header = `📋 *Conteo pestañinas*\n🏬 Tienda: *${store_name}*\n📅 ${date}\n✅ ${counted_products()}/${PRODUCTS.length} referencias · ${total_units()} unidades\n`;
  const brand_sections = Object.entries(group_by_brand(PRODUCTS))
    .map(([brand, products]) => `\n*${brand}*\n` + products.map(report_line).join("\n") + "\n");
  return (header + brand_sections.join("")).trim() + "\n\n¡Gracias! 💗";
}

function download_csv() {
  const header = ["Tienda", "Fecha", "Codigo Barra", "Codigo", "Nombre", "Marca", "Conteo"];
  const rows = PRODUCTS.map((product) => [store_name, today_iso(), product.barcode, product.code, product.name, product.brand, daily_count.counts[product.code] ?? ""]);
  const csv_text = [header, ...rows].map((row) => row.map(csv_cell).join(";")).join("\n");
  const link = document.createElement("a");
  // The byte order mark makes Excel read the accents correctly
  link.href = URL.createObjectURL(new Blob(["﻿" + csv_text], { type: "text/csv" }));
  link.download = `conteo_pestaninas_${normalize_text(store_name).replace(/\s+/g, "_")}_${today_iso()}.csv`;
  link.click();
}

const report_line = (product) => `• ${product.code} ${product.name}: ${daily_count.counts[product.code] ?? "SIN CONTAR"}`;
const csv_cell = (value) => `"${String(value).replace(/"/g, '""')}"`;

function group_by_brand(products) {
  const groups = {};
  products.forEach((product) => (groups[product.brand] ??= []).push(product));
  return groups;
}
