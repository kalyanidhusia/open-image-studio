# Scene 1: an expression table fills in, block by block -> "too many dimensions"

build_scene <- function(txt, ctx) {
  source(file.path(ctx$episode_dir, "data.R"), local = TRUE)
  d <- pca_data()
  set.seed(1)
  idx <- sample(nrow(d$X), 60)
  M <- scale(d$X[idx, 1:30])
  df <- expand.grid(sample = seq_len(nrow(M)), gene = seq_len(ncol(M)))
  df$value <- pmax(pmin(as.vector(M), 2.5), -2.5)
  df$block <- ceiling(df$sample / 10)

  ggplot(df, aes(sample, gene, fill = value)) +
    geom_tile(colour = ctx$col$bg, linewidth = 0.4) +
    scale_fill_gradient2(low = ctx$col$accent1, mid = ctx$col$bg, high = ctx$col$accent2,
                         midpoint = 0, guide = "none") +
    scale_x_continuous(expand = c(0, 0)) +
    scale_y_continuous(expand = c(0, 0)) +
    labs(x = txt$x, y = txt$y) +          # title/subtitle are drawn in the header zone
    theme_bare() +
    transition_states(block, transition_length = 1, state_length = 1, wrap = FALSE) +
    enter_fade() +
    shadow_mark()
}
