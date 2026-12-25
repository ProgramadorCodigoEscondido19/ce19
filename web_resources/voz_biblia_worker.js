(() => {
  let contador = 0;
  const pendientes = new Map();
  self.ce19VozBiblia = (metodo, argumentos) => new Promise(resolver => {
    const id = ++contador;
    const demora = setTimeout(() => {
      pendientes.delete(id);
      resolver(JSON.stringify({error: "El navegador no respondió a la operación."}));
    }, 90000);
    pendientes.set(id, resultado => { clearTimeout(demora); resolver(resultado); });
    self.postMessage({ce19Voz: true, id, metodo, argumentos});
  });
  self.addEventListener("message", evento => {
    if (!evento.data?.ce19VozRespuesta) return;
    evento.stopImmediatePropagation();
    const id = evento.data.ce19VozRespuesta;
    pendientes.get(id)?.(evento.data.resultado);
    pendientes.delete(id);
  });
})();
