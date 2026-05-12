// TCIH graph rendering with Cytoscape.js + dagre layout.
// Reads the JSON payload printed by `{{ cy_json|json_script:"cy-data" }}`.

(function () {
  const dataNode = document.getElementById("cy-data");
  if (!dataNode) return;
  const cyDiv = document.getElementById("cy");
  if (!cyDiv) return;

  const payload = JSON.parse(dataNode.textContent);
  const elements = payload.elements || [];

  function truncate(s, n) {
    s = String(s || "");
    return s.length > n ? s.slice(0, n - 1) + "…" : s;
  }

  const cy = cytoscape({
    container: cyDiv,
    elements: elements.map((el) => {
      const d = el.data;
      if (d.kind === "vertex") {
        d.display = truncate(d.label, 38);
      } else if (d.kind === "edge_hub") {
        d.display = d.label;
      }
      return el;
    }),
    style: [
      {
        selector: 'node[kind = "vertex"]',
        style: {
          shape: "round-rectangle",
          "background-color": "#1d222c",
          "border-color": "#6ea8ff",
          "border-width": 1.5,
          "color": "#e6e9ef",
          "label": "data(display)",
          "text-wrap": "wrap",
          "text-max-width": 220,
          "text-valign": "center",
          "text-halign": "center",
          "padding": "10px",
          "font-size": 11,
          "width": "label",
          "height": "label",
        },
      },
      {
        selector: 'node[kind = "vertex"][discharge = "dis"]',
        style: {
          "border-color": "#ff9a3c",
          "border-style": "dashed",
        },
      },
      {
        selector: 'node[kind = "edge_hub"]',
        style: {
          shape: "diamond",
          "background-color": "#c4a8ff",
          "border-color": "#7e6bbf",
          "border-width": 1,
          "color": "#0e1116",
          "label": "data(display)",
          "font-size": 10,
          "width": 22,
          "height": 22,
        },
      },
      {
        selector: 'edge[kind = "fan_in"]',
        style: {
          "line-color": "#6ea8ff",
          "target-arrow-color": "#6ea8ff",
          "target-arrow-shape": "triangle",
          "curve-style": "bezier",
          "width": 1.2,
          "arrow-scale": 0.9,
        },
      },
      {
        selector: 'edge[kind = "fan_out"]',
        style: {
          "line-color": "#9aa7ff",
          "target-arrow-color": "#9aa7ff",
          "target-arrow-shape": "triangle",
          "curve-style": "bezier",
          "width": 1.5,
          "arrow-scale": 1.1,
        },
      },
      {
        selector: ":selected",
        style: { "background-color": "#6ea8ff", color: "#0e1116" },
      },
    ],
    layout: {
      name: "dagre",
      rankDir: "TB",
      nodeSep: 30,
      rankSep: 60,
    },
    wheelSensitivity: 0.2,
    minZoom: 0.3,
    maxZoom: 2.5,
  });

  // Show vertex info on tap
  cy.on("tap", 'node[kind = "vertex"]', function (evt) {
    const n = evt.target;
    const d = n.data();
    const ctx = (d.context || []).join(", ") || "∅";
    cyDiv.title =
      `id: ${d.id}\nφ: ${d.label}\nΓ: {${ctx}}\nτ: ${d.sort}\nδ: ${d.discharge}`;
  });
  cy.on("tap", 'node[kind = "edge_hub"]', function (evt) {
    const d = evt.target.data();
    const sub = JSON.stringify(d.substitution || {}, null, 1);
    cyDiv.title = `rule: ${d.rule}\nσ:\n${sub}`;
  });
})();
