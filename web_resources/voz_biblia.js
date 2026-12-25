(() => {
  let base, grabador, flujo, toma, finalizar, claveToma;
  let cola = [], posicion = 0, generacion = 0, urlAudio;
  const reproductor = new Audio();
  const sesion = navigator.mediaSession;
  const pausar = () => reproductor.pause();
  const detener = () => {
    generacion++;
    cola = [];
    reproductor.pause();
    reproductor.removeAttribute("src");
    reproductor.load();
    if (urlAudio) URL.revokeObjectURL(urlAudio);
    urlAudio = null;
    if (sesion) {
      sesion.metadata = null;
      sesion.playbackState = "none";
    }
  };

  function abrirBase() {
    return base ??= new Promise((resolver, rechazar) => {
      const peticion = indexedDB.open("ce19-mi-voz", 1);
      peticion.onupgradeneeded = () => peticion.result.createObjectStore("versiculos");
      peticion.onsuccess = () => resolver(peticion.result);
      peticion.onerror = () => rechazar(peticion.error);
    }).catch(error => {
      base = null;
      throw error;
    });
  }

  async function operar(modo, tarea) {
    const db = await abrirBase();
    return new Promise((resolver, rechazar) => {
      const transaccion = db.transaction("versiculos", modo);
      const peticion = tarea(transaccion.objectStore("versiculos"));
      transaccion.oncomplete = () => resolver(peticion.result);
      transaccion.onabort = () => rechazar(transaccion.error || peticion.error);
    });
  }

  async function audioEn(indice) {
    const version = ++generacion;
    const pista = cola[indice];
    if (!pista) return detener();
    const blob = pista.blob || await operar("readonly", tabla => tabla.get(pista.clave));
    if (version !== generacion) return;
    if (!blob) return audioEn(indice + 1);
    posicion = indice;
    if (urlAudio) URL.revokeObjectURL(urlAudio);
    urlAudio = URL.createObjectURL(blob);
    reproductor.src = urlAudio;
    if (sesion && typeof MediaMetadata !== "undefined") {
      sesion.metadata = new MediaMetadata({title: pista.titulo, artist: "CE19 · Mi voz"});
    }
    await reproductor.play();
  }

  const saltar = delta => {
    const siguiente = posicion + delta;
    if (siguiente >= 0 && siguiente < cola.length) audioEn(siguiente).catch(detener);
  };
  reproductor.onended = () => audioEn(posicion + 1).catch(detener);
  reproductor.onplay = () => { if (sesion) sesion.playbackState = "playing"; };
  reproductor.onpause = () => { if (sesion && cola.length) sesion.playbackState = "paused"; };
  for (const [accion, manejador] of Object.entries({
    play: () => reproductor.play().catch(detener), pause: pausar, stop: detener,
    previoustrack: () => saltar(-1), nexttrack: () => saltar(1),
  })) {
    try { sesion?.setActionHandler(accion, manejador); } catch (_) { /* acción no disponible */ }
  }

  function liberarMicrofono() {
    flujo?.getTracks().forEach(pista => pista.stop());
    flujo = undefined;
  }

  function descartar() {
    if (grabador?.state === "recording") grabador.stop();
    grabador = toma = finalizar = claveToma = undefined;
    liberarMicrofono();
  }

  async function iniciar(clave) {
    if (grabador?.state === "recording") throw Error("Ya hay una grabación activa.");
    if (!navigator.mediaDevices || typeof MediaRecorder === "undefined") {
      throw Error("Este navegador necesita acceso al micrófono mediante HTTPS.");
    }
    detener();
    descartar();
    try {
      flujo = await navigator.mediaDevices.getUserMedia({audio: {channelCount: {ideal: 1}}});
      const mimeType = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"]
        .find(tipo => MediaRecorder.isTypeSupported(tipo));
      const opciones = {audioBitsPerSecond: 40000, ...(mimeType ? {mimeType} : {})};
      const actual = new MediaRecorder(flujo, opciones);
      grabador = actual;
      claveToma = clave;
      const bloques = [];
      finalizar = new Promise(resolver => {
        actual.ondataavailable = evento => { if (evento.data.size) bloques.push(evento.data); };
        actual.onstop = () => resolver(new Blob(bloques, {type: actual.mimeType}));
        actual.onerror = () => resolver(null);
      });
      actual.start();
    } catch (error) {
      descartar();
      if (error.name === "NotAllowedError") throw Error("Permití el acceso al micrófono para grabar.");
      throw error;
    }
  }

  async function manejar(metodo, datos) {
    const prefijo = `${datos.libro}/${datos.capitulo}/`;
    const clave = prefijo + datos.versiculo;
    switch (metodo) {
      case "listar": {
        const claves = await operar("readonly", tabla => tabla.getAllKeys(IDBKeyRange.bound(prefijo, prefijo + "\uffff")));
        return claves.map(valor => Number(valor.slice(prefijo.length)));
      }
      case "grabar": await iniciar(clave); return true;
      case "terminar": {
        const activa = grabador;
        if (activa?.state !== "recording") throw Error("La grabación se interrumpió.");
        activa.stop();
        const audio = await finalizar;
        if (grabador !== activa) throw Error("Se descartó la toma.");
        liberarMicrofono();
        toma = audio;
        if (!toma?.size) throw Error("La toma no contiene audio.");
        return true;
      }
      case "guardar":
        if (!toma?.size) throw Error("Primero grabá una toma.");
        await operar("readwrite", tabla => tabla.put(toma, claveToma));
        descartar();
        navigator.storage?.persist?.().catch(() => {});
        return true;
      case "descartar": descartar(); return true;
      case "borrar": await operar("readwrite", tabla => tabla.delete(clave)); return true;
      case "probar":
        if (!toma?.size) throw Error("No hay una toma para escuchar.");
        detener();
        cola = [{blob: toma, titulo: "Vista previa"}];
        await audioEn(0);
        return true;
      case "reproducir":
        detener();
        cola = datos.versiculos.map(n => ({
          clave: prefijo + n,
          titulo: n === 0 ? datos.referencia : `${datos.referencia}:${n}`,
        }));
        await audioEn(0);
        return true;
      case "detener": detener(); return true;
      case "leer": {
        const blob = await operar("readonly", tabla => tabla.get(clave));
        if (!blob) throw Error("La grabación no está disponible.");
        const base64 = await new Promise((resolver, rechazar) => {
          const lector = new FileReader();
          lector.onload = () => resolver(lector.result.split(",")[1]);
          lector.onerror = () => rechazar(lector.error);
          lector.readAsDataURL(blob);
        });
        const extension = blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm";
        return {base64, extension};
      }
      default: throw Error("Acción de grabación desconocida.");
    }
  }

  window.ce19ProcesarVoz = (mensaje, trabajador) => {
    if (!mensaje?.ce19Voz) return false;
    const responder = resultado => trabajador.postMessage({ce19VozRespuesta: mensaje.id, resultado: JSON.stringify(resultado)});
    manejar(mensaje.metodo, JSON.parse(mensaje.argumentos)).then(
      valor => responder({valor}), error => responder({error: error.message || "No se pudo completar la acción."}),
    );
    return true;
  };
  window.addEventListener("pagehide", () => { descartar(); detener(); });
})();
