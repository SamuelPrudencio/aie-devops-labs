"""Front mínimo para consumir o agente publicado: um formulário que chama POST /chamado."""

PAGINA = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atendimento Quantum Commerce</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 40rem; margin: 2rem auto; padding: 0 1rem; }
  textarea { width: 100%; box-sizing: border-box; padding: .6rem; font: inherit; }
  button { margin-top: .6rem; padding: .5rem 1.2rem; font: inherit; }
  dt { font-weight: 600; margin-top: .8rem; } dd { margin: 0; white-space: pre-wrap; }
</style>
</head>
<body>
<h1>Atendimento Quantum Commerce</h1>
<form id="form">
  <label for="texto">Descreva o problema com a sua compra</label>
  <textarea id="texto" rows="5" maxlength="6000" required></textarea>
  <button id="enviar">Enviar chamado</button>
</form>
<p id="aviso" role="status"></p>
<dl id="saida"></dl>
<script>
const campos = { resposta: "Resposta", categoria: "Categoria", documento: "Política consultada",
                 modelo: "Modelo", prompt_versao: "Versão do prompt" };
const el = (id) => document.getElementById(id);
el("form").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  el("saida").replaceChildren();
  el("aviso").textContent = "Analisando o chamado...";
  el("enviar").disabled = true;
  try {
    const r = await fetch("/chamado", { method: "POST", headers: { "content-type": "application/json" },
                                        body: JSON.stringify({ texto: el("texto").value }) });
    if (!r.ok) throw new Error("erro " + r.status);
    const dados = await r.json();
    for (const [chave, rotulo] of Object.entries(campos)) {
      const dt = document.createElement("dt"), dd = document.createElement("dd");
      dt.textContent = rotulo;
      dd.textContent = dados[chave] || "-";
      el("saida").append(dt, dd);
    }
    el("aviso").textContent = "";
  } catch (erro) {
    el("aviso").textContent = "Não foi possível atender agora (" + erro.message + "). Tente de novo.";
  } finally {
    el("enviar").disabled = false;
  }
});
</script>
</body>
</html>
"""
