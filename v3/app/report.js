/* The count report: WhatsApp text and CSV download */
function build_report_text() {
  const date = new Date().toLocaleDateString("es-CO", { day: "2-digit", month: "2-digit", year: "numeric" });
  const header = `📋 *Conteo pestañinas*\n🏬 Tienda: *${store_name}*\n📅 ${date}\n✅ ${counted_products()}/${PRODUCTS.length} referencias · ${total_units()} unidades\n`;
  const brand_sections = Object.entries(group_by_brand(PRODUCTS))
    .map(([brand, products]) => `\n*${brand}*\n` + products.map(report_line).join("\n") + "\n");
  return (header + brand_sections.join("") + labels_section()).trim() + "\n\n¡Gracias! 💗";
}

// Lists the units counted without a printed barcode so their labels can be printed
function labels_section() {
  const unlabeled_products = PRODUCTS.filter((product) => mode_count(product.code, "unlabeled") > 0);
  if (!unlabeled_products.length) return "";
  const lines = unlabeled_products.map((product) => `• ${product.code} ${product.name}: ${mode_count(product.code, "unlabeled")}`);
  return `\n🏷️ *Etiquetas por imprimir: ${labels_to_print()}*\n` + lines.join("\n") + "\n";
}

function download_csv() {
  const header = ["Tienda", "Fecha", "Codigo Barra", "Codigo", "Nombre", "Marca", "Conteo", "Con codigo", "Sin codigo"];
  const rows = PRODUCTS.map((product) => [store_name, today_iso(), product.barcode, product.code, product.name, product.brand, ...csv_counts(product.code)]);
  const csv_text = [header, ...rows].map((row) => row.map(csv_cell).join(";")).join("\n");
  const link = document.createElement("a");
  // The byte order mark makes Excel read the accents correctly
  link.href = URL.createObjectURL(new Blob(["﻿" + csv_text], { type: "text/csv" }));
  link.download = `conteo_pestaninas_${normalize_text(store_name).replace(/\s+/g, "_")}_${today_iso()}.csv`;
  link.click();
}

const csv_counts = (code) => [is_product_counted(code) ? product_units(code) : "", mode_count(code, "labeled") ?? "", mode_count(code, "unlabeled") ?? ""];

function report_line(product) {
  if (!is_product_counted(product.code)) return `• ${product.code} ${product.name}: SIN CONTAR`;
  const unlabeled = mode_count(product.code, "unlabeled");
  return `• ${product.code} ${product.name}: ${product_units(product.code)}${unlabeled ? ` (${unlabeled} sin código)` : ""}`;
}
const csv_cell = (value) => `"${String(value).replace(/"/g, '""')}"`;

function group_by_brand(products) {
  const groups = {};
  products.forEach((product) => (groups[product.brand] ??= []).push(product));
  return groups;
}
