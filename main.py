import logging

import pygame

from post_stamp import theme
from post_stamp.game import Game


def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    pygame.init()
    screen = pygame.display.set_mode(theme.WINDOW_SIZE)
    pygame.display.set_caption(theme.TITLE)
    clock = pygame.time.Clock()
    game = Game()

    running = True
    while running:
        dt = clock.tick(theme.FPS) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEMOTION:
                game.mouse = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.mouse = event.pos
                game.handle_click(event.pos)
        game.update(dt)
        game.draw(screen)
        pygame.mouse.set_visible(not game.hides_cursor)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
