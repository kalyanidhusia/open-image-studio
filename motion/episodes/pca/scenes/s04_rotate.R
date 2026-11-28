# Scene 4: rotate the cloud onto the new axes, then keep only PC1 -> each sample gets a score

build_scene <- function(txt, ctx) {
  source(file.path(ctx$episode_dir, "data.R"), local = TRUE)
  pts <- cloud_2d()
  pc <- prcomp(pts[, c("x", "y")], center = TRUE, scale. = FALSE)
  s <- pc$x
  if (cor(s[, 1], pts$x) < 0) s[, 1] <- -s[, 1]
  states <- unlist(txt$states)

  df <- rbind(
    data.frame(id = pts$id, x = pts$x,  y = pts$y,  score = s[, 1], state = states[1]),
    data.frame(id = pts$id, x = s[, 1], y = s[, 2], score = s[, 1], state = states[2]),
    data.frame(id = pts$id, x = s[, 1], y = 0,      score = s[, 1], state = states[3])
  )
  df$state <- factor(df$state, levels = states)

  ggplot(df, aes(x, y, colour = score, group = id)) +
    geom_hline(yintercept = 0, colour = ctx$col$accent2, linewidth = 1.1, alpha = 0.8) +
    geom_point(size = 3.6, alpha = 0.9) +
    scale_colour_gradient(low = ctx$col$accent1, high = ctx$col$accent2, guide = "none") +
    coord_equal(xlim = c(-4.5, 4.5), ylim = c(-4.5, 4.5)) +
    labs(title = "{closest_state}", x = txt$x, y = NULL) +
    theme(axis.text = element_blank()) +
    transition_states(state, transition_length = 2, state_length = 1.5, wrap = FALSE) +
    ease_aes("cubic-in-out")
}
