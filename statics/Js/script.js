(function () {
    const valoresM2 = window.__VALORES_M2__ || {};
    const iaBosquejo = Boolean(window.__IA_BOSQUEJO__);
    let desglosePct =
        window.__DESGLOSE_PCT_SSR__ || {
            materiales: 50,
            mano_obra: 40,
            otros: 10,
        };

    const form = document.getElementById("form-presupuesto");
    const m2Input = document.getElementById("m2");
    const precioInput = document.getElementById("precio-m2");
    const monedaInput = document.getElementById("moneda");
    const cotizacionInput = document.getElementById("cotizacion");
    const cotizacionStatus = document.getElementById("cotizacion-status");
    const cotizacionAuto = document.getElementById("cotizacion-auto");
    let modoAuto = true;
    let ultimaCotizacion = null;
    let consultaValida = false;
    let consultandoCotizacion = false;
    const cotizacionWrap = document.getElementById("cotizacion-wrap");
    const superficies = Object.fromEntries(["cochera","pergola","deck"].map(k => [k, document.getElementById("extra-" + k)]));
    const extrasSelect = document.getElementById("extras");
    const proyectoInput = document.getElementById("proyecto-nombre");
    const ideaCliente = document.getElementById("idea-cliente");
    const btnCalcular = document.getElementById("btn-calcular");
    const btnBosquejo = document.getElementById("btn-bosquejo-ia");
    const bosquejoEstado = document.getElementById("bosquejo-estado");
    const bosquejoSalida = document.getElementById("bosquejo-salida");
    const formError = document.getElementById("form-error");
    const resultado = document.getElementById("resultado");
    const tipoResumen = document.getElementById("tipo-resumen");
    const tipoButtons = document.querySelectorAll(".tipo-card[data-tipo]");
    const panelReglas = document.getElementById("panel-reglas");
    const panelReglasBody = document.getElementById("panel-reglas-body");

    let tipoSeleccionado = null;
    let ultimoPayloadCalc = null;
    let versionFormulario = 0;

    function formatMoney(value, moneda = "USD") {
        return new Intl.NumberFormat("es-AR", {
            style: "currency", currency: moneda, currencyDisplay: "code",
            minimumFractionDigits: 0, maximumFractionDigits: 2,
        }).format(Number(value) || 0);
    }

    function textoDesglose(pct) {
        return (
            "Del subtotal orientativo: materiales " +
            pct.materiales +
            " %, mano de obra " +
            pct.mano_obra +
            " %, otros " +
            pct.otros +
            " %."
        );
    }

    function syncReglasDesdeServidor() {
        if (!panelReglas || !panelReglasBody) return;

        fetch("/api/reglas")
            .then((res) => {
                if (!res.ok) throw new Error("bad status");
                return res.json();
            })
            .then((data) => {
                if (data.desglose_porcentajes) {
                    desglosePct = data.desglose_porcentajes;
                }
                panelReglasBody.textContent =
                    textoDesglose(desglosePct) +
                    " Porcentajes orientativos.";
                panelReglas.classList.remove("panel-reglas--error");
                panelReglas.hidden = false;
            })
            .catch(() => {
                panelReglasBody.textContent =
                    textoDesglose(desglosePct) +
                    " Porcentajes orientativos.";
                panelReglas.classList.add("panel-reglas--error");
                panelReglas.hidden = false;
            });

        fetch("/api/config")
            .then((r) => r.json())
            .then((cfg) => {
                if (btnBosquejo && typeof cfg.ia_bosquejo === "boolean") {
                    btnBosquejo.disabled = !cfg.ia_bosquejo;
                }
            })
            .catch(() => {});
    }

    function showError(message) {
        formError.textContent = message;
        formError.classList.remove("d-none");
    }

    function clearError() {
        formError.textContent = "";
        formError.classList.add("d-none");
    }

    function setLoading(loading) {
        btnCalcular.disabled = loading;
        btnCalcular.setAttribute("aria-busy", loading ? "true" : "false");
        btnCalcular.textContent = loading ? "Calculando…" : "Calcular presupuesto";
    }

    function actualizarResumen() {
        const precioPropio = precioInput.value === "" ? null : Number(precioInput.value);
        if (precioPropio !== null && Number.isFinite(precioPropio) && precioPropio > 0) {
            tipoResumen.textContent = "Costo personalizado: " + formatMoney(precioPropio) + " por m².";
        } else if (tipoSeleccionado && valoresM2[tipoSeleccionado] != null) {
            tipoResumen.textContent = "Costo de referencia: " + formatMoney(valoresM2[tipoSeleccionado]) + " por m².";
        } else {
            tipoResumen.textContent = "";
        }
    }

    function invalidarResultado() {
        versionFormulario += 1;
        ultimoPayloadCalc = null;
        resultado.classList.add("d-none");
        clearError();
    }

    function setTipoSeleccionado(tipo) {
        tipoSeleccionado = tipo;
        tipoButtons.forEach((btn) => {
            const active = btn.dataset.tipo === tipo;
            btn.classList.toggle("activo", active);
            btn.setAttribute("aria-pressed", active ? "true" : "false");
        });
        actualizarResumen();
    }

    tipoButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            if (tipoSeleccionado !== btn.dataset.tipo) invalidarResultado();
            setTipoSeleccionado(btn.dataset.tipo);
        });
    });

    [m2Input, precioInput, extrasSelect, ...Object.values(superficies)].forEach((input) => {
        input.addEventListener("input", () => {
            invalidarResultado();
            actualizarResumen();
        });
    });

    async function actualizarCotizacion() {
        if (consultandoCotizacion) return;
        consultandoCotizacion = true;
        try {
            const r = await fetch("/api/cotizacion", { cache: "no-store" });
            if (!r.ok) throw new Error("sin cotización");
            const data = await r.json();
            if (!Number.isFinite(data.venta) || data.venta <= 0) throw new Error("dato inválido");
            const fecha = new Date(data.fechaActualizacion);
            if (Number.isNaN(fecha.getTime())) throw new Error("fecha inválida");
            ultimaCotizacion = data;
            consultaValida = true;
            if (modoAuto) {
                const fechaLocal = new Intl.DateTimeFormat("es-AR", {
                    dateStyle: "short", timeStyle: "short", timeZone: "America/Argentina/Buenos_Aires"
                }).format(fecha);
                cotizacionStatus.textContent = "Blue venta: " + formatMoney(data.venta, "ARS") + " · Ámbito (vía DolarApi) · " + fechaLocal + (ultimoPayloadCalc ? " · Aplicable al recalcular." : "");
                if (!ultimoPayloadCalc && !btnCalcular.disabled) {
                    cotizacionInput.value = data.venta;
                }
            }
        } catch {
            consultaValida = false;
            if (modoAuto) {
                if (!ultimoPayloadCalc) cotizacionInput.value = "";
                cotizacionStatus.textContent = "Cotización automática no disponible. Ingresá un valor manual.";
            }
        } finally {
            consultandoCotizacion = false;
        }
    }

    cotizacionInput.addEventListener("input", () => {
        modoAuto = false;
        cotizacionStatus.textContent = "Cotización manual";
        invalidarResultado();
    });
    cotizacionAuto.addEventListener("click", () => {
        modoAuto = true;
        invalidarResultado();
        if (consultaValida && ultimaCotizacion) cotizacionInput.value = ultimaCotizacion.venta;
        else cotizacionInput.value = "";
        actualizarCotizacion();
    });
    monedaInput.addEventListener("change", () => {
        cotizacionWrap.hidden = monedaInput.value !== "ARS";
        invalidarResultado();
        if (monedaInput.value === "ARS" && modoAuto) {
            if (consultaValida && ultimaCotizacion) cotizacionInput.value = ultimaCotizacion.venta;
            actualizarCotizacion();
        }
    });
    actualizarCotizacion();
    setInterval(actualizarCotizacion, 300000);

    const superficieRapida = document.getElementById("superficie-rapida");
    const superficieValor = document.getElementById("superficie-valor");
    const heroCalcular = document.getElementById("hero-calcular");
    if (superficieRapida && superficieValor && heroCalcular) {
        superficieRapida.addEventListener("input", () => {
            superficieValor.textContent = superficieRapida.value + " m²";
        });
        heroCalcular.addEventListener("click", () => {
            m2Input.value = superficieRapida.value;
            invalidarResultado();
        });
    }

    function renderCostChart(data) {
        if (!Number.isFinite(data.total) || data.total <= 0) return "";
        const items = [
            ["Materiales", "materiales", data.materiales],
            ["Mano de obra", "mano-obra", data.mano_obra],
            ["Otros", "otros", data.otros],
            ["Extras", "extras", data.extras],
        ].filter(([, , valor]) => Number.isFinite(valor) && valor > 0);
        const bar = items.map(([, clase, valor]) =>
            `<span class="cost-chart-segment segment-${clase}" style="width:${100 * valor / data.total}%"></span>`
        ).join("");
        const key = items.map(([nombre, clase, valor]) =>
            `<li><span class="cost-chart-swatch segment-${clase}"></span>${nombre} ${(100 * valor / data.total).toFixed(1).replace(".", ",")}%</li>`
        ).join("");
        return `<figure class="cost-chart" aria-label="Distribución del costo total">
            <div class="cost-chart-bar" aria-hidden="true">${bar}</div>
            <ul class="cost-chart-key">${key}</ul>
        </figure>`;
    }

    function renderResultado(data) {
        const pct = data.desglose_porcentajes || desglosePct;
        const filas = [
            ["Subtotal (m² × referencia)", data.subtotal],
            ["Materiales (" + pct.materiales + " % del subtotal)", data.materiales],
            ["Mano de obra (" + pct.mano_obra + " % del subtotal)", data.mano_obra],
            ["Otros (" + pct.otros + " % del subtotal)", data.otros],
            ...data.adicionales.map(a => [a.nombre + " (" + a.m2 + " m²)", a.total]),
            ["Otros adicionales", data.otros_adicionales],
        ];

        const cuerpo = filas
            .map(
                ([label, valor]) =>
                    `<div class="result-row"><span>${label}</span><strong>${formatMoney(
                        valor, data.moneda
                    )}</strong></div>`
            )
            .join("");

        resultado.innerHTML = `
            <h3 class="h5 mb-3">Resultado</h3>
            <p class="small text-muted">${data.personalizado ? "Estimación con costo ingresado por el usuario." : "Estimación con precios de referencia."}</p>
            <p class="small text-muted mb-3">
                ${data.tipo_etiqueta} · Superficie: <strong>${data.m2}</strong> m² · Referencia aplicada: <strong>${formatMoney(
            data.precio_m2, data.moneda
        )}</strong> / m²
            </p>
            ${data.moneda === "ARS" ? `<p class="small text-muted">Cotización aplicada: ${formatMoney(data.cotizacion, "ARS")} por USD · Equivalente: ${formatMoney(data.total_usd, "USD")}</p>` : ""}
            <p class="small text-muted">Desglose porcentual orientativo del costo de vivienda.</p>
            ${renderCostChart(data)}
            <div class="result-table" role="region" aria-label="Desglose del presupuesto">
                ${cuerpo}
            </div>
            <div class="result-total mt-3 pt-3">
                <span class="fw-medium">Total estimado</span>
                <span class="result-total__amount">${formatMoney(data.total, data.moneda)}</span>
            </div>
            <div class="result-actions mt-4 d-flex flex-wrap gap-2">
                <button type="button" class="btn btn-outline-primary btn-pill" id="btn-pdf-descarga">
                    Descargar PDF
                </button>
            </div>
        `;
        resultado.classList.remove("d-none");
    }

    function descargarPdf() {
        if (!ultimoPayloadCalc) {
            showError("Primero calculá el presupuesto para poder exportar el PDF.");
            return;
        }
        const proyecto = (proyectoInput && proyectoInput.value.trim()) || "Presupuesto obra";
        clearError();
        const btn = document.getElementById("btn-pdf-descarga");
        if (btn) {
            btn.disabled = true;
            btn.textContent = "Generando PDF…";
        }
        fetch("/exportar/pdf", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ...ultimoPayloadCalc, proyecto }),
        })
            .then(async (res) => {
                if (!res.ok) {
                    let msg = "No se pudo generar el PDF.";
                    try {
                        const j = await res.json();
                        if (j && j.error) msg = j.error;
                    } catch {
                        /* ignore */
                    }
                    throw new Error(msg);
                }
                return res.blob();
            })
            .then((blob) => {
                const dispo = blob.type === "application/pdf";
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = "buildcalc-presupuesto.pdf";
                a.rel = "noopener";
                document.body.appendChild(a);
                a.click();
                a.remove();
                URL.revokeObjectURL(url);
                if (!dispo) {
                    showError("La respuesta no parece un PDF. Revisá la consola del servidor.");
                }
            })
            .catch((err) => {
                showError(err.message || "Error al descargar el PDF.");
            })
            .finally(() => {
                const b = document.getElementById("btn-pdf-descarga");
                if (b) {
                    b.disabled = false;
                    b.textContent = "Descargar PDF";
                }
            });
    }

    resultado.addEventListener("click", (e) => {
        const t = e.target;
        if (t && t.id === "btn-pdf-descarga") {
            descargarPdf();
        }
    });

    if (btnBosquejo) {
        btnBosquejo.addEventListener("click", () => {
            if (!iaBosquejo && btnBosquejo.disabled) return;
            const brief = (ideaCliente && ideaCliente.value) || "";
            if (brief.trim().length < 10) {
                if (bosquejoEstado) bosquejoEstado.textContent = "Escribí al menos 10 caracteres en la idea del cliente.";
                if (ideaCliente) ideaCliente.focus();
                return;
            }
            if (bosquejoEstado) bosquejoEstado.textContent = "Generando…";
            const m2Raw = m2Input.value.trim().replace(",", ".");
            const m2 = parseFloat(m2Raw);
            const body = {
                brief: brief.trim(),
                tipo: tipoSeleccionado || undefined,
            };
            if (!Number.isNaN(m2) && m2 > 0) {
                body.m2 = m2;
            }
            btnBosquejo.disabled = true;
            fetch("/api/bosquejo", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
            })
                .then(async (res) => {
                    const data = await res.json().catch(() => ({}));
                    if (!res.ok) {
                        const msg =
                            (data && data.error) ||
                            "No se pudo generar el bosquejo. Revisá la configuración de IA en el servidor.";
                        throw new Error(msg);
                    }
                    return data;
                })
                .then((data) => {
                    if (bosquejoSalida) {
                        bosquejoSalida.textContent = data.texto || "";
                        bosquejoSalida.classList.remove("d-none");
                    }
                    if (bosquejoEstado) bosquejoEstado.textContent = "Listo.";
                })
                .catch((err) => {
                    if (bosquejoEstado) bosquejoEstado.textContent = err.message || "Error.";
                })
                .finally(() => {
                    btnBosquejo.disabled = !iaBosquejo;
                    fetch("/api/config")
                        .then((r) => r.json())
                        .then((cfg) => {
                            if (typeof cfg.ia_bosquejo === "boolean") {
                                btnBosquejo.disabled = !cfg.ia_bosquejo;
                            }
                        })
                        .catch(() => {
                            btnBosquejo.disabled = !iaBosquejo;
                        });
                });
        });
    }

    form.addEventListener("submit", (e) => {
        e.preventDefault();
        clearError();

        const m2Raw = m2Input.value.trim().replace(",", ".");
        const m2 = parseFloat(m2Raw);
        if (!m2Raw || !Number.isFinite(m2) || m2 <= 0 || m2 > 1000000) {
            showError("Ingresá una superficie válida en m² (mayor a cero).");
            m2Input.focus();
            return;
        }

        if (!tipoSeleccionado) {
            showError("Elegí un sistema constructivo y nivel.");
            return;
        }

        const extras = extrasSelect.value === "" ? 0 : Number(extrasSelect.value);
        const precio = precioInput.value === "" ? null : Number(precioInput.value);
        if (!Number.isFinite(extras) || extras < 0 || extras > 1000000000) {
            showError("Ingresá un importe adicional válido en USD.");
            return;
        }
        if (precio !== null && (!Number.isFinite(precio) || precio <= 0 || precio > 100000000)) {
            showError("Ingresá un costo por m² válido.");
            return;
        }
        const superficiesM2 = Object.fromEntries(Object.entries(superficies).map(([k, input]) => [k, input.value === "" ? 0 : Number(input.value)]));
        if (Object.values(superficiesM2).some(v => !Number.isFinite(v) || v < 0 || v > 1000000)) {
            showError("Ingresá superficies adicionales válidas.");
            return;
        }
        const moneda = monedaInput.value;
        if (moneda === "ARS" && modoAuto) {
            if (!consultaValida || !ultimaCotizacion) {
                showError("No hay cotización automática disponible. Ingresá un valor manual.");
                return;
            }
            cotizacionInput.value = ultimaCotizacion.venta;
        }
        const cotizacion = moneda === "ARS" ? Number(cotizacionInput.value) : null;
        if (moneda === "ARS" && (!Number.isFinite(cotizacion) || cotizacion <= 0 || cotizacion > 100000000)) {
            showError("Ingresá la cotización en pesos por dólar.");
            cotizacionInput.focus();
            return;
        }
        const payload = { m2, tipo: tipoSeleccionado, extras, precio_m2: precio, superficies: superficiesM2, moneda, cotizacion };
        const versionSolicitud = versionFormulario;
        ultimoPayloadCalc = null;
        setLoading(true);
        resultado.classList.add("d-none");

        fetch("/calcular", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        })
            .then(async (res) => {
                const data = await res.json().catch(() => ({}));
                if (!res.ok) {
                    const msg =
                        data && data.error
                            ? data.error
                            : "No se pudo calcular. Probá de nuevo en unos segundos.";
                    throw new Error(msg);
                }
                return data;
            })
            .then((data) => {
                if (versionSolicitud !== versionFormulario) return;
                ultimoPayloadCalc = payload;
                renderResultado(data);
                resultado.scrollIntoView({ behavior: "smooth", block: "nearest" });
            })
            .catch((err) => {
                if (versionSolicitud === versionFormulario) showError(err.message || "Hubo un error de conexión.");
            })
            .finally(() => {
                setLoading(false);
            });
    });

    document.addEventListener("DOMContentLoaded", syncReglasDesdeServidor);
})();
