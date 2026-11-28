# Pick the first installed font for a language from brand.yaml.
# ragg + textshaping do proper shaping for Devanagari (conjuncts, matras),
# which the default png() device often gets wrong.

pick_family <- function(lang, brand) {
  prefs <- unlist(brand$fonts[[lang]])
  if (is.null(prefs)) prefs <- unlist(brand$fonts[["en"]])
  available <- unique(systemfonts::system_fonts()$family)
  hit <- intersect(prefs, available)
  if (length(hit)) return(hit[1])
  if (identical(lang, "hi")) {
    warning("No Devanagari font from brand.yaml is installed; Hindi text may not render. ",
            "Run python motion/doctor.py for help.", call. = FALSE)
  }
  "sans"
}
