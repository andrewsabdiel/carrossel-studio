// Extrai os pins NOVOS de uma pasta do Pinterest. Não rode este arquivo direto:
// gere a versão travada nas pastas autorizadas com
//   python pinterest_sync.py --config <config.json> --gerar-extrator
// e rode o resultado na página da pasta, com o navegador logado pelo usuário
// (ferramenta de JavaScript do navegador; prefixe com "await " se ela exigir).
//
// Devolve texto: 1ª linha "pasta total=N encontrados=M novos=K", depois "ID caminho.jpg" por pin
// novo. Junte as saídas das pastas num .txt e rode pinterest_sync.py --importar.
// Só lê a página; não baixa nada. Lembra no localStorage do navegador (chave "chave_vistos" do
// config; padrão "carrossel_studio_pins_vistos") o que já devolveu; para recaptar tudo, apague essa chave.
// O Pinterest descarrega os pins que saem da tela, por isso a rolagem é feita em passos.
// Depende da estrutura da página do Pinterest e pode quebrar se ela mudar.
(async () => {
  const PERMITIDAS = __PERMITIDAS__;
  const slug = decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "");
  if (!PERMITIDAS.includes(slug)) {
    return `ERRO pasta "${slug}" não autorizada; nada foi extraído`;
  }
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  // O cabeçalho da pasta mostra "N Pins". Usamos N para parar antes da seção "mais ideias".
  const m = document.body.innerText.match(/(\d[\d.,]*)\s+pins?\b/i);
  const total = m ? parseInt(m[1].replace(/[.,]/g, ""), 10) : null;
  const seen = new Map();
  const collect = () => {
    for (const a of document.querySelectorAll('a[href*="/pin/"]')) {
      const id = ((a.getAttribute("href") || "").match(/\/pin\/(\d+)/) || [])[1];
      const img = a.querySelector('img[src*="pinimg.com"]');
      if (id && img && !seen.has(id)) seen.set(id, img.currentSrc || img.src);
    }
  };
  window.scrollTo(0, 0);
  await sleep(1500);
  let semNovos = 0;
  for (let i = 0; i < 200 && semNovos < 6; i++) {
    const antes = seen.size;
    collect();
    if (total !== null && seen.size >= total) break;
    window.scrollBy(0, Math.round(window.innerHeight * 0.7));
    await sleep(900);
    semNovos = seen.size === antes ? semNovos + 1 : 0;
  }
  collect();
  let pins = [...seen].map(([id, src]) => ({
    id,
    img_url: src.replace(/\/(\d+x[^\/]*|originals)\//, "/736x/"),
  }));
  if (total !== null) pins = pins.slice(0, total);
  const KEY = __CHAVE__;
  const vistos = new Set(JSON.parse(localStorage.getItem(KEY) || "[]"));
  const novos = pins.filter((p) => !vistos.has(p.id));
  novos.forEach((p) => vistos.add(p.id));
  localStorage.setItem(KEY, JSON.stringify([...vistos]));
  return [`${slug} total=${total} encontrados=${pins.length} novos=${novos.length}`]
    .concat(novos.map((p) => `${p.id} ${p.img_url.replace("https://i.pinimg.com/736x/", "")}`))
    .join("\n");
})();
