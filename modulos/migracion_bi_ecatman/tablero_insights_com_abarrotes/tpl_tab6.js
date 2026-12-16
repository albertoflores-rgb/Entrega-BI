// ===== TAB 6: Preparación Diciembre 2026 =====
// El contenido se carga como srcdoc para aislar completamente los estilos,
// Chart.js y mini pestañas del análisis local del resto del tablero.
const DICIEMBRE_2026_SRC = __DICIEMBRE_2026_SRC__;
const diciembreFrame = document.getElementById('diciembre2026Frame');
if (diciembreFrame) diciembreFrame.srcdoc = DICIEMBRE_2026_SRC;
