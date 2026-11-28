# Minimal scene: a histogram that sharpens as the sample size grows.
# Rules: define build_scene(txt, ctx) and return a gganimate object.
# The theme, fonts, size (1080x1920), length and layout zones are set for you.
# Do NOT set title/subtitle here: they come from episode.yaml and are drawn in the header zone.
# labs(title = ...) is for a SHORT dynamic state label only, e.g. "n = {closest_state}".
# ctx$palette, ctx$col$accent1..3, ctx$col$fg/muted/bg are the brand colours.

build_scene <- function(txt, ctx) {
  set.seed(42)
  sizes <- c(20, 100, 500, 2000)
  df <- do.call(rbind, lapply(sizes, function(n) data.frame(n = n, value = rnorm(n))))
  df$n <- factor(df$n, levels = sizes)

  ggplot(df, aes(value)) +
    geom_histogram(aes(y = after_stat(density)), bins = 30,
                   fill = ctx$col$accent1, colour = ctx$col$bg) +
    stat_function(fun = dnorm, colour = ctx$col$accent2, linewidth = 1.4) +
    coord_cartesian(xlim = c(-4, 4), ylim = c(0, 0.6)) +
    labs(title = "n = {closest_state}", x = txt$x, y = NULL) +
    transition_states(n, transition_length = 1, state_length = 2, wrap = FALSE) +
    ease_aes("cubic-in-out")
}
