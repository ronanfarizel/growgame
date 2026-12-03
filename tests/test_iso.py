from game.iso import grid_to_screen, screen_to_grid, tile_at


def test_ida_e_volta():
    for gx, gy in [(0, 0), (3.25, 1.5), (7.9, 0.1), (2, 6)]:
        sx, sy = grid_to_screen(gx, gy)
        bx, by = screen_to_grid(sx, sy)
        assert abs(bx - gx) < 1e-9 and abs(by - gy) < 1e-9


def test_centro_do_tile():
    sx, sy = grid_to_screen(3.5, 2.5)
    assert tile_at(sx, sy) == (3, 2)
