# Ripulisce i link negli articoli scritti dal CMS, prima che Jekyll li converta:
# 1. "Copia URL" del CMS incolla indirizzi completi (http://localhost:4014/assets/...,
#    https://www.fisicatecnica.org/...): diventano relativi, così funzionano ovunque.
# 2. Link relativi a un file caricato: (locandina.pdf) ("Copia nome" nelle bozze) o
#    (assets/uploads/locandina.pdf) senza barra iniziale diventano /assets/uploads/locandina.pdf,
#    se il file esiste in assets/uploads.
# 3. Se una parola è stata collegata a pezzi ([locandin](x)[a](x)), i pezzi
#    con lo stesso indirizzo vengono uniti in un solo link.
SITO = %r{\((?:https?://(?:localhost|127\.0\.0\.1)(?::\d+)?|https?://(?:www\.)?fisicatecnica\.org)(/[^)\s]*)\)}
NOME = %r{\]\((?:\./)?(?:assets/uploads/)?([^)\s/:#?]+\.[A-Za-z0-9]{2,5})\)}
PEZZI = /\[([^\]\n]*)\]\(([^)\s]+)\)\[([^\]\n]*)\]\(\2\)/

Jekyll::Hooks.register :posts, :pre_render do |post|
  testo = post.content.gsub(SITO, '(\1)')
  testo = testo.gsub(NOME) do
    nome = Regexp.last_match(1)
    File.exist?(File.join(post.site.source, "assets/uploads", nome)) ? "](/assets/uploads/#{nome})" : Regexp.last_match(0)
  end
  testo = testo.gsub(PEZZI, '[\1\3](\2)') while testo.match?(PEZZI)
  post.content = testo
  Array(post.data["allegati"]).each do |a|
    next unless a.is_a?(Hash) && a["file"].is_a?(String)
    a["file"] = a["file"].sub(%r{\Ahttps?://[^/]+(?=/assets/uploads/|/wp-content/uploads/)}, "")
  end
end
