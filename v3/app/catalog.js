/* Product catalog and store configuration */
const PRODUCTS = [
  ["P303", "P303", "Primer Pestañas Esika", "Esika"],
  ["200118939", "P1532", "Mascara De Pestañas Magnetic Lash", "Cyzone"],
  ["200109566", "P1533", "Mascara De Pestañas Max Volume Lash", "Cyzone"],
  ["200119225", "P545", "Mascara de pestañas Ultra Curl Lash Studio Look", "Cyzone"],
  ["200116082", "P426", "Mega Benefit Mega Mascara de Pestañas", "Esika"],
  ["P460", "P460", "Mega Full Curve Mascara de Pestañas a Prueba de Agua", "Esika"],
  ["200117468", "P1129", "Mega Full Size Máscara de Pestañas a Prueba de Agua", "Esika"],
  ["00200117467", "P1128", "Mega Full Size Máscara de Pestañas Fácil Retirado", "Esika"],
  ["200121137", "P1130", "Mega Full Volume 4D Máscara de Pestañas", "Esika"],
  ["200116194", "P1131", "Mega Full Volume Máscara de Pestañas", "Esika"],
  ["200116110", "P1132", "Mega Tubing Extensions Máscara de Pestañas", "Esika"],
  ["000200105071", "P164", "Máscara tratante y sérum para pestañas 6 g", "Lbel"],
  ["P477", "P477", "Mega Black Mascara de Pestañas", "Maquillaje"],
  ["0014373", "P157", "Mascara De Pestañas Crece Extreme", "Yanbal"],
  ["0014390", "P1583", "Mascara De Pestañas Iron Infinity", "Yanbal"],
  ["0014157", "P1581", "Mascara De Pestañas Super Lift", "Yanbal"],
  ["0014158", "P1582", "Mascara De Pestañas Ultra Resist", "Yanbal"],
  ["0013768", "P535", "Mascara De Pestañas XL", "Yanbal"],
].map(([barcode, code, name, brand]) => ({ barcode, code, name, brand }));

// Stores offered on the welcome screen; any other name can be typed there
const STORES = ["Soacha", "Bosa", "Kennedy", "Suba"];

// Optional expected stock per product code, e.g. { P303: 5, P1532: 3 }
const EXPECTED_STOCK = {};

// Every product uses these photos unless PRODUCT_PHOTOS gives its own,
// e.g. P1532: { box: "img/P1532_caja.jpg", store: "img/P1532_tienda.jpg" }
const DEFAULT_PHOTOS = { box: "img/empacada.jpg", store: "img/imagen_tienda.jpg" };
const PRODUCT_PHOTOS = {};
