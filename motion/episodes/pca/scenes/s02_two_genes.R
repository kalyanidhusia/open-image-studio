# Scene 2: plot two (uninformative) genes; the three cell types pile on top of each other

build_scene <- function(txt, ctx) {
  source(file.path(ctx$episode_dir, "data.R"), local = TRUE)
  d <- pca_data()
  types <- unlist(txt$types)
  df <- data.frame(
    id = seq_len(nrow(d$X)),
    x = z(d$X[, d$quiet[1]]),
    y = z(d$X[, d$quiet[2]]),
    type = factor(types[match(d$type, c("A", "B", "C"))], levels = types)
  )

  ggplot(df, aes(x, y, colour = type, group = id)) +
    geom_point(size = 4.2, alpha = 0.9) +
    scale_colour_manual(values = ctx$palette) +
    coord_equal(xlim = c(-3, 3), ylim = c(-3, 3)) +
    labs(x = txt$x, y = txt$y) +
    transition_states(type, transition_length = 1, state_length = 2, wrap = FALSE) +
    enter_grow() + enter_fade() +
    shadow_mark()
}
