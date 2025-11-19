import pygame
import sys
import os
import copy
from pathlib import Path

# --- Sthirank (Constants) ---
BOARD_WIDTH = 800
BOARD_HEIGHT = 800
PANEL_WIDTH = 200
WIDTH = BOARD_WIDTH + PANEL_WIDTH
HEIGHT = BOARD_HEIGHT
ROWS = 8
COLS = 8
SQSIZE = BOARD_WIDTH // COLS  # Board ke har square ka size


# --- Color Class ---
class Color:
    """Halke aur gehre rangon ka joda represent karta hai."""

    def __init__(self, light, dark):
        self.light = light
        self.dark = dark


# --- Theme Class ---
class Theme:
    """Game board aur highlights ke liye color themes define karta hai."""

    def __init__(self, light_bg, dark_bg, light_trace, dark_trace, light_moves, dark_moves, coords_color_light,
                 coords_color_dark):
        self.bg = Color(light_bg, dark_bg)  # Squares ke background colors
        self.trace = Color(light_trace, dark_trace)  # Pichli chaal ke liye highlight colors
        self.moves = Color(light_moves, dark_moves)  # Sambhavit chaalon ke liye highlight colors
        self.coords = Color(coords_color_light, coords_color_dark)  # Coordinates text ke liye colors

    def change_theme(self):
        """Theme badalne ke liye halke aur gehre rangon ko aapas mein badalta hai."""
        self.bg.light, self.bg.dark = self.bg.dark, self.bg.light
        self.trace.light, self.trace.dark = self.trace.dark, self.trace.light
        self.moves.light, self.moves.dark = self.moves.dark, self.moves.light
        self.coords.light, self.coords.dark = self.coords.dark, self.coords.light


# --- Sound Class ---
class Sound:
    """Game events ke liye sound playback handle karta hai."""

    def __init__(self, path):
        self.path = path
        # Sound load karne se pehle Pygame mixer initialize hona chahiye
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        try:
            self.sound = pygame.mixer.Sound(path)
        except pygame.error as e:
            print(f"Chetaavni: Sound {path} load nahi ho saka: {e}. Dummy sound chalaya jayega.")

            class DummySound:  # Agar loading fail ho to fallback dummy sound
                def play(self): pass

            self.sound = DummySound()

    def play(self):
        """Load kiye gaye sound ko play karta hai."""
        self.sound.play()


# --- Square Class ---
class Square:
    """Chess board par ek single square ko represent karta hai."""

    def __init__(self, row, col, piece=None):
        self.row = row
        self.col = col
        self.piece = piece

    def has_piece(self):
        """Check karta hai ki square par abhi koi piece hai ya nahi."""
        return self.piece is not None

    def isempty(self):
        """Check karta hai ki square khaali hai ya nahi."""
        return not self.has_piece()

    def has_team_piece(self, color):
        """Check karta hai ki square par diye gaye rang ki team ka piece hai ya nahi."""
        return self.has_piece() and self.piece.color == color

    def has_rival_piece(self, color):
        """Check karta hai ki square par dushman team ka piece hai ya nahi."""
        return self.has_piece() and self.piece.color != color

    def isempty_or_rival(self, color):
        """Check karta hai ki square khaali hai ya dushman ka piece hai."""
        return self.isempty() or self.has_rival_piece(color)

    def __eq__(self, other):
        """Do Square objects ko row aur column ke आधार par barabari ke liye compare karta hai."""
        return isinstance(other, Square) and self.row == other.row and self.col == other.col

    def __hash__(self):
        """Square objects ko sets/dictionaries mein istemal karne ki anumati deta hai."""
        return hash((self.row, self.col))

    def __repr__(self):
        piece_repr = self.piece.name[0].upper() if self.has_piece() else "-"
        return f"({self.row},{self.col} {piece_repr})"

    def __deepcopy__(self, memo):
        _id = id(self)
        if _id in memo:
            return memo[_id]

        new_instance = self.__class__.__new__(self.__class__)
        memo[_id] = new_instance

        new_instance.row = self.row
        new_instance.col = self.col
        new_instance.piece = copy.deepcopy(self.piece, memo) if self.piece else None

        return new_instance

    @staticmethod
    def in_range(row, col):
        """Check karta hai ki diya gaya row aur column board ke range mein hai ya nahi."""
        return 0 <= row < ROWS and 0 <= col < COLS

    @staticmethod
    def get_alphacol(col):
        """Column index ko uske algebraic notation mein convert karta hai (jaise, 0 -> 'a')."""
        ALPHABETS = {0: 'a', 1: 'b', 2: 'c', 3: 'd', 4: 'e', 5: 'f', 6: 'g', 7: 'h'}
        return ALPHABETS[col]


# --- Move Class ---
class Move:
    """
    Chessboard par ek chaal ko represent karta hai.
    Special moves ke liye flags aur capture kiye gaye piece ka reference shamil hai.
    """

    def __init__(self, initial, final, captured_piece=None, is_en_passant=False, is_castling=False):
        self.initial = initial
        self.final = final
        self.captured_piece = captured_piece
        self.is_en_passant = is_en_passant
        self.is_castling = is_castling

    def __eq__(self, other):
        """Do Move objects ko barabari ke liye compare karta hai."""
        if not isinstance(other, Move):
            return NotImplemented
        return self.initial == other.initial and \
            self.final == other.final and \
            self.is_en_passant == other.is_en_passant and \
            self.is_castling == other.is_castling

    def __hash__(self):
        """Move objects ko sets/dictionaries mein istemal karne ki anumati deta hai."""
        return hash((self.initial, self.final, self.is_en_passant, self.is_castling))

    def __str__(self):
        """Chaal ka string representation."""
        cap = f" x {self.captured_piece.name}" if self.captured_piece else ""
        ep = " (ep)" if self.is_en_passant else ""
        cast = " (castling)" if self.is_castling else ""
        return f"Move: {self.initial.row},{self.initial.col} to {self.final.row},{self.final.col}{cap}{ep}{cast}"


# --- Piece Classes ---
class Piece:
    """Sabhi chess pieces ke liye base class."""

    def __init__(self, name, color, value, texture=None, texture_rect=None):
        self.name = name
        self.color = color
        self.value = value
        self.moved = False
        self.moves = []
        self.texture = texture
        self.texture_rect = texture_rect
        self.set_texture()

    def set_texture(self, size=80):
        """Piece ke image texture ka path set karta hai aur use load karta hai."""
        base_dir = Path(__file__).parent
        texture_path = base_dir / 'assets' / 'images' / f'{self.color}_{self.name}.png'
        try:
            self.texture = pygame.image.load(str(texture_path))
            self.texture = pygame.transform.scale(self.texture, (size, size))
        except pygame.error as e:
            print(
                f"Error loading texture for {self.color}_{self.name} from {texture_path}: {e}. Using fallback/default.")
            self.texture = pygame.Surface((size, size), pygame.SRCALPHA)
            self.texture.fill((200, 200, 200, 150))
            font = pygame.font.SysFont('Arial', size // 3)
            text = font.render(self.name[0].upper(), True, (0, 0, 0))
            text_rect = text.get_rect(center=(size // 2, size // 2))
            self.texture.blit(text, text_rect)

    def add_move(self, move):
        """Piece ki sambhavit chaalon ki list mein ek valid chaal jodta hai."""
        self.moves.append(move)

    def clear_moves(self):
        """Piece ke liye sambhavit chaalon ki list ko saaf karta hai."""
        self.moves = []

    def __deepcopy__(self, memo):
        _id = id(self)
        if _id in memo:
            return memo[_id]

        new_instance = self.__class__.__new__(self.__class__)
        memo[_id] = new_instance

        new_instance.name = self.name
        new_instance.color = self.color
        new_instance.value = self.value
        new_instance.moved = self.moved
        new_instance.moves = copy.deepcopy(self.moves, memo)

        if isinstance(self, Pawn):
            new_instance.dir = self.dir
        elif isinstance(self, King):
            new_instance.left_rook = copy.deepcopy(self.left_rook, memo) if self.left_rook else None
            new_instance.right_rook = copy.deepcopy(self.right_rook, memo) if self.right_rook else None

        new_instance.texture = None
        new_instance.texture_rect = None

        return new_instance

    def __repr__(self):
        return f"{self.color}_{self.name}"


class Pawn(Piece):
    """Ek Pawn piece ko represent karta hai."""

    def __init__(self, color):
        super().__init__('pawn', color, 1.0)
        self.dir = -1 if color == 'white' else 1

    def is_promotion_rank(self, row):
        """Check karta hai ki pawn apne promotion rank par hai ya nahi."""
        return (self.color == 'white' and row == 0) or \
            (self.color == 'black' and row == ROWS - 1)

    def calc_moves(self, initial_row, initial_col, board, validate_check=True):
        self.clear_moves()

        def _add_move_if_valid(move_obj):
            if validate_check:
                if not board.in_check_after_move(self, move_obj):
                    self.add_move(move_obj)
            else:
                self.add_move(move_obj)

        # Normal 1-step move
        possible_move_row = initial_row + self.dir
        if Square.in_range(possible_move_row, initial_col):
            if board.squares[possible_move_row][initial_col].isempty():
                initial = Square(initial_row, initial_col)
                final = Square(possible_move_row, initial_col)
                _add_move_if_valid(Move(initial, final))

                # 2-step initial move
                if not self.moved:
                    possible_move_row_2 = initial_row + 2 * self.dir
                    if Square.in_range(possible_move_row_2, initial_col) and board.squares[possible_move_row_2][
                        initial_col].isempty():
                        initial = Square(initial_row, initial_col)
                        final = Square(possible_move_row_2, initial_col)
                        _add_move_if_valid(Move(initial, final))

        # Capture moves (diagonal)
        for col_offset in [-1, 1]:
            target_row = initial_row + self.dir
            target_col = initial_col + col_offset
            if Square.in_range(target_row, target_col):
                target_square = board.squares[target_row][target_col]
                if target_square.has_rival_piece(self.color):
                    initial = Square(initial_row, initial_col)
                    final = Square(target_row, target_col, target_square.piece)
                    _add_move_if_valid(Move(initial, final))

        # En Passant
        if board.en_passant_target_sq:
            ep_target_row, ep_target_col = board.en_passant_target_sq.row, board.en_passant_target_sq.col

            if (self.color == 'white' and initial_row == 3) or \
                    (self.color == 'black' and initial_row == 4):

                if ep_target_row == initial_row + self.dir and abs(ep_target_col - initial_col) == 1:
                    captured_pawn_row = initial_row
                    captured_pawn_col = ep_target_col
                    captured_pawn_sq = board.squares[captured_pawn_row][captured_pawn_col]

                    if captured_pawn_sq.has_rival_piece(self.color) and isinstance(captured_pawn_sq.piece, Pawn):
                        initial = Square(initial_row, initial_col)
                        final = Square(ep_target_row, ep_target_col)
                        _add_move_if_valid(Move(initial, final, captured_pawn_sq.piece, is_en_passant=True))


class Knight(Piece):
    """Ek Knight piece ko represent karta hai."""

    def __init__(self, color):
        super().__init__('knight', color, 3.0)

    def calc_moves(self, initial_row, initial_col, board, validate_check=True):
        self.clear_moves()

        def _add_move_if_valid(move_obj):
            if validate_check:
                if not board.in_check_after_move(self, move_obj):
                    self.add_move(move_obj)
            else:
                self.add_move(move_obj)

        possible_moves = [
            (initial_row - 2, initial_col - 1), (initial_row - 2, initial_col + 1),
            (initial_row - 1, initial_col - 2), (initial_row - 1, initial_col + 2),
            (initial_row + 1, initial_col - 2), (initial_row + 1, initial_col + 2),
            (initial_row + 2, initial_col - 1), (initial_row + 2, initial_col + 1),
        ]

        for target_row, target_col in possible_moves:
            if Square.in_range(target_row, target_col):
                target_square = board.squares[target_row][target_col]
                if target_square.isempty_or_rival(self.color):
                    initial = Square(initial_row, initial_col)
                    final = Square(target_row, target_col, target_square.piece)
                    _add_move_if_valid(Move(initial, final))


class Bishop(Piece):
    """Ek Bishop piece ko represent karta hai."""

    def __init__(self, color):
        super().__init__('bishop', color, 3.0)

    def calc_moves(self, initial_row, initial_col, board, validate_check=True):
        self.clear_moves()

        def _add_move_if_valid(move_obj):
            if validate_check:
                if not board.in_check_after_move(self, move_obj):
                    self.add_move(move_obj)
            else:
                self.add_move(move_obj)

        directions = [(-1, -1), (-1, 1), (1, -1), (1, 1)]

        for dr, dc in directions:
            for i in range(1, 8):
                target_row = initial_row + dr * i
                target_col = initial_col + dc * i

                if Square.in_range(target_row, target_col):
                    target_square = board.squares[target_row][target_col]

                    if target_square.isempty():
                        initial = Square(initial_row, initial_col)
                        final = Square(target_row, target_col)
                        _add_move_if_valid(Move(initial, final))
                    elif target_square.has_rival_piece(self.color):
                        initial = Square(initial_row, initial_col)
                        final = Square(target_row, target_col, target_square.piece)
                        _add_move_if_valid(Move(initial, final))
                        break
                    elif target_square.has_team_piece(self.color):
                        break
                else:
                    break


class Rook(Piece):
    """Ek Rook piece ko represent karta hai."""

    def __init__(self, color):
        super().__init__('rook', color, 5.0)

    def calc_moves(self, initial_row, initial_col, board, validate_check=True):
        self.clear_moves()

        def _add_move_if_valid(move_obj):
            if validate_check:
                if not board.in_check_after_move(self, move_obj):
                    self.add_move(move_obj)
            else:
                self.add_move(move_obj)

        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

        for dr, dc in directions:
            for i in range(1, 8):
                target_row = initial_row + dr * i
                target_col = initial_col + dc * i

                if Square.in_range(target_row, target_col):
                    target_square = board.squares[target_row][target_col]
                    if target_square.isempty():
                        initial = Square(initial_row, initial_col)
                        final = Square(target_row, target_col)
                        _add_move_if_valid(Move(initial, final))
                    elif target_square.has_rival_piece(self.color):
                        initial = Square(initial_row, initial_col)
                        final = Square(target_row, target_col, target_square.piece)
                        _add_move_if_valid(Move(initial, final))
                        break
                    elif target_square.has_team_piece(self.color):
                        break
                else:
                    break


class Queen(Piece):
    """Ek Queen piece ko represent karta hai."""

    def __init__(self, color):
        super().__init__('queen', color, 9.0)

    def calc_moves(self, initial_row, initial_col, board, validate_check=True):
        self.clear_moves()

        def _add_move_if_valid(move_obj):
            if validate_check:
                if not board.in_check_after_move(self, move_obj):
                    self.add_move(move_obj)
            else:
                self.add_move(move_obj)

        directions = [
            (-1, 0), (1, 0), (0, -1), (0, 1),
            (-1, -1), (-1, 1), (1, -1), (1, 1)
        ]

        for dr, dc in directions:
            for i in range(1, 8):
                target_row = initial_row + dr * i
                target_col = initial_col + dc * i

                if Square.in_range(target_row, target_col):
                    target_square = board.squares[target_row][target_col]
                    if target_square.isempty():
                        initial = Square(initial_row, initial_col)
                        final = Square(target_row, target_col)
                        _add_move_if_valid(Move(initial, final))
                    elif target_square.has_rival_piece(self.color):
                        initial = Square(initial_row, initial_col)
                        final = Square(target_row, target_col, target_square.piece)
                        _add_move_if_valid(Move(initial, final))
                        break
                    elif target_square.has_team_piece(self.color):
                        break
                else:
                    break


class King(Piece):
    """Ek King piece ko represent karta hai."""

    def __init__(self, color):
        super().__init__('king', color, 10000.0)
        self.left_rook = None
        self.right_rook = None

    def calc_moves(self, initial_row, initial_col, board, validate_check=True):
        self.clear_moves()

        # Normal moves
        possible_moves = [
            (initial_row - 1, initial_col - 1), (initial_row - 1, initial_col), (initial_row - 1, initial_col + 1),
            (initial_row, initial_col - 1), (initial_row, initial_col + 1),
            (initial_row + 1, initial_col - 1), (initial_row + 1, initial_col), (initial_row + 1, initial_col + 1),
        ]

        for r_check, c_check in possible_moves:
            if Square.in_range(r_check, c_check):
                target_square = board.squares[r_check][c_check]
                if target_square.isempty_or_rival(self.color):
                    # King ke liye, humein sirf yeh check karna hai ki destination square attacked hai ya nahi
                    if validate_check:
                        # Ek temporary board banayein taaki hum chaal simulate kar sakein
                        temp_board = copy.deepcopy(board)
                        temp_king = temp_board.squares[initial_row][initial_col].piece
                        temp_board.move(temp_king, Move(Square(initial_row, initial_col), Square(r_check, c_check)))
                        if not temp_board.is_check(self.color):
                            self.add_move(Move(Square(initial_row, initial_col), target_square, target_square.piece))
                    else:
                        self.add_move(Move(Square(initial_row, initial_col), target_square, target_square.piece))

        # Castling moves
        if not self.moved and validate_check:
            # King-side
            right_rook = board.squares[initial_row][7].piece
            if isinstance(right_rook, Rook) and not right_rook.moved:
                if board.squares[initial_row][5].isempty() and board.squares[initial_row][6].isempty():
                    if not board.is_check(self.color) and \
                            not board.square_is_attacked(initial_row, 5, self.color) and \
                            not board.square_is_attacked(initial_row, 6, self.color):
                        self.add_move(Move(Square(initial_row, initial_col), Square(initial_row, 6), is_castling=True))

            # Queen-side
            left_rook = board.squares[initial_row][0].piece
            if isinstance(left_rook, Rook) and not left_rook.moved:
                if board.squares[initial_row][1].isempty() and board.squares[initial_row][2].isempty() and \
                        board.squares[initial_row][3].isempty():
                    if not board.is_check(self.color) and \
                            not board.square_is_attacked(initial_row, 2, self.color) and \
                            not board.square_is_attacked(initial_row, 3, self.color):
                        self.add_move(Move(Square(initial_row, initial_col), Square(initial_row, 2), is_castling=True))


# --- Board Class ---
class Board:
    """Chessboard ko represent karta hai aur piece movements aur game state manage karta hai."""

    def __init__(self):
        self.squares = [[0 for _ in range(COLS)] for _ in range(ROWS)]
        self._create()
        self._add_pieces('white')
        self._add_pieces('black')
        self.last_move = None
        self.en_passant_target_sq = None

    def _create(self):
        """Board par sabhi squares ko initialize karta hai."""
        for row in range(ROWS):
            for col in range(COLS):
                self.squares[row][col] = Square(row, col)

    def _add_pieces(self, color):
        """Diye gaye rang ke liye shuruaati pieces ko board par jodta hai."""
        pawn_row, back_row = (6, 7) if color == 'white' else (1, 0)

        for col in range(COLS):
            self.squares[pawn_row][col].piece = Pawn(color)

        self.squares[back_row][0].piece = Rook(color)
        self.squares[back_row][1].piece = Knight(color)
        self.squares[back_row][2].piece = Bishop(color)
        self.squares[back_row][3].piece = Queen(color)
        self.squares[back_row][4].piece = King(color)
        self.squares[back_row][5].piece = Bishop(color)
        self.squares[back_row][6].piece = Knight(color)
        self.squares[back_row][7].piece = Rook(color)

        king = self.squares[back_row][4].piece
        king.left_rook = self.squares[back_row][0].piece
        king.right_rook = self.squares[back_row][7].piece

    def __deepcopy__(self, memo):
        _id = id(self)
        if _id in memo:
            return memo[_id]

        new_instance = self.__class__.__new__(self.__class__)
        memo[_id] = new_instance

        new_instance.squares = copy.deepcopy(self.squares, memo)
        new_instance.last_move = copy.deepcopy(self.last_move, memo) if self.last_move else None
        new_instance.en_passant_target_sq = copy.deepcopy(self.en_passant_target_sq,
                                                          memo) if self.en_passant_target_sq else None

        return new_instance

    def calc_moves(self, piece, row, col, validate_check=True):
        """Ek piece ke liye valid moves calculate aur store karta hai."""
        piece.clear_moves()
        piece.calc_moves(row, col, self, validate_check)

    def move(self, piece, move):
        """Board par diye gaye piece ke liye ek chaal chalta hai."""
        initial = move.initial
        final = move.final

        self.squares[initial.row][initial.col].piece = None
        self.squares[final.row][final.col].piece = piece
        piece.moved = True

        if move.is_castling:
            # Castling mein, rook ko captured_piece ke roop mein pass nahi kiya jaata
            if final.col == 6:  # King-side
                rook = self.squares[initial.row][7].piece
                self.squares[initial.row][7].piece = None
                self.squares[initial.row][5].piece = rook
                if rook: rook.moved = True
            elif final.col == 2:  # Queen-side
                rook = self.squares[initial.row][0].piece
                self.squares[initial.row][0].piece = None
                self.squares[initial.row][3].piece = rook
                if rook: rook.moved = True

        if move.is_en_passant:
            captured_pawn_row = initial.row
            captured_pawn_col = final.col
            self.squares[captured_pawn_row][captured_pawn_col].piece = None

        self.last_move = move

    def set_en_passant_target_square(self, move):
        """Agar pawn ne double-step move kiya hai to en_passant_target_sq set karta hai."""
        self.en_passant_target_sq = None
        piece = self.squares[move.final.row][move.final.col].piece
        if isinstance(piece, Pawn) and abs(move.initial.row - move.final.row) == 2:
            self.en_passant_target_sq = Square(move.initial.row + piece.dir, move.final.col)

    def get_king_square(self, color):
        """Diye gaye rang ke king ka Square object return karta hai."""
        for row in range(ROWS):
            for col in range(COLS):
                if self.squares[row][col].has_piece():
                    piece = self.squares[row][col].piece
                    if isinstance(piece, King) and piece.color == color:
                        return self.squares[row][col]
        return None

    def is_check(self, color, board_state=None):
        """Pata lagata hai ki diye gaye rang ka king check mein hai ya nahi."""
        if board_state is None: board_state = self
        king_square = board_state.get_king_square(color)
        if not king_square: return False
        return board_state.square_is_attacked(king_square.row, king_square.col, color, board_state)

    def in_check_after_move(self, piece, move):
        """Chaal ko simulate karta hai aur check karta hai ki king check mein hai ya nahi."""
        temp_board = copy.deepcopy(self)
        temp_piece_on_board = temp_board.squares[move.initial.row][move.initial.col].piece
        if temp_piece_on_board is None: return False

        temp_board.move(temp_piece_on_board, move)
        return temp_board.is_check(piece.color, board_state=temp_board)

    def square_is_attacked(self, row, col, color, board_state=None):
        """Check karta hai ki ek square par dushman ke piece dwara हमला ho raha hai ya nahi."""
        if board_state is None: board_state = self
        opponent_color = 'white' if color == 'black' else 'black'

        # Pawn attacks
        pawn_dir = 1 if opponent_color == 'black' else -1
        for dc in [-1, 1]:
            r_check, c_check = row - pawn_dir, col + dc
            if Square.in_range(r_check, c_check):
                p = board_state.squares[r_check][c_check].piece
                if isinstance(p, Pawn) and p.color == opponent_color: return True

        # Knight attacks
        knight_moves = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
        for dr, dc in knight_moves:
            r_check, c_check = row + dr, col + dc
            if Square.in_range(r_check, c_check):
                p = board_state.squares[r_check][c_check].piece
                if isinstance(p, Knight) and p.color == opponent_color: return True

        # King attacks
        king_moves = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        for dr, dc in king_moves:
            r_check, c_check = row + dr, col + dc
            if Square.in_range(r_check, c_check):
                p = board_state.squares[r_check][c_check].piece
                if isinstance(p, King) and p.color == opponent_color: return True

        # Straight and Diagonal attacks
        for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
            for i in range(1, 8):
                r_check, c_check = row + dr * i, col + dc * i
                if not Square.in_range(r_check, c_check): break
                p = board_state.squares[r_check][c_check].piece
                if p:
                    is_straight = (dr == 0 or dc == 0)
                    is_diagonal = (dr != 0 and dc != 0)
                    if p.color == opponent_color:
                        if (isinstance(p, Rook) and is_straight) or \
                                (isinstance(p, Bishop) and is_diagonal) or \
                                isinstance(p, Queen):
                            return True
                    break
        return False

    def get_all_valid_moves(self, color):
        """Diye gaye rang ke liye sabhi legal moves collect karta hai."""
        all_moves = []
        for r in range(ROWS):
            for c in range(COLS):
                if self.squares[r][c].has_team_piece(color):
                    piece = self.squares[r][c].piece
                    # Pass validate_check=True to filter moves that put king in check
                    self.calc_moves(piece, r, c, validate_check=True)
                    all_moves.extend(piece.moves)
        return all_moves

    def is_checkmate(self, color):
        """Checks if the given color is in checkmate."""
        if self.is_check(color):
            if not self.get_all_valid_moves(color):
                return True
        return False

    def is_stalemate(self, color):
        """Checks if the given color is in stalemate."""
        if not self.is_check(color):
            if not self.get_all_valid_moves(color):
                return True
        return False


# --- Dragger Class ---
class Dragger:
    """Handles dragging functionality for pieces."""

    def __init__(self):
        self.piece = None
        self.dragging = False
        self.mouseX = 0
        self.mouseY = 0
        self.initial_row = 0
        self.initial_col = 0

    def update_blit(self, surface):
        """Updates the position and blits the dragged piece."""
        if self.piece and self.piece.texture:  # Ensure texture exists before blitting
            # Re-set texture size to 128 for dragging if it's not already
            if self.piece.texture.get_width() != 128:
                self.piece.set_texture(size=128)
            self.piece.texture_rect = self.piece.texture.get_rect(center=(self.mouseX, self.mouseY))
            surface.blit(self.piece.texture, self.piece.texture_rect)

    def update_mouse(self, pos):
        """Updates the mouse coordinates."""
        self.mouseX = max(0, min(pos[0], WIDTH))
        self.mouseY = max(0, min(pos[1], HEIGHT))

    def save_initial(self, row, col):
        """Saves the initial logical row and column where dragging started."""
        self.initial_row = row
        self.initial_col = col

    def drag_piece(self, piece):
        """Starts dragging a piece."""
        self.piece = piece
        self.dragging = True

    def undrag_piece(self):
        """Stops dragging the piece."""
        if self.piece:  # Only reset texture if there was a piece being dragged
            self.piece.set_texture(size=80)  # Reset to normal size
        self.piece = None
        self.dragging = False


# --- Config Class ---
class Config:
    """Manages game configuration including theme and sounds."""

    def __init__(self):
        pygame.font.init()  # Ensure font module is initialized
        self.font = pygame.font.SysFont(None, 24)  # Default font
        self.themes = []
        self._add_themes()
        self.idx = 0  # Current theme index
        self.set_theme(self.idx)  # Set initial theme

        self.move_sound = self._load_sound('move')
        self.capture_sound = self._load_sound('capture')

    def _load_sound(self, sound_type):
        """Loads a sound file."""
        base_dir = Path(__file__).parent
        sound_path = base_dir / 'assets' / 'sounds' / f'{sound_type}.wav'
        try:
            return pygame.mixer.Sound(str(sound_path))
        except pygame.error as e:
            print(f"Warning: Could not load {sound_type} sound from {sound_path}: {e}. Sound will not play.")

            class DummySound:  # Return a dummy object if sound loading fails
                def play(self): pass

            return DummySound()

    def _add_themes(self):
        """Adds predefined color themes to the list."""
        self.themes = [
            Theme(  # Default Green
                light_bg=(234, 235, 200), dark_bg=(119, 154, 88),
                light_trace=(0, 255, 0, 120), dark_trace=(0, 200, 0, 120),
                light_moves=(200, 200, 0, 100), dark_moves=(255, 255, 0, 100),
                coords_color_light=(50, 50, 50), coords_color_dark=(200, 200, 200)
            ),
            Theme(  # Brown
                light_bg=(235, 209, 166), dark_bg=(165, 117, 80),
                light_trace=(245, 234, 100, 120), dark_trace=(209, 185, 59, 120),
                light_moves=(190, 100, 100, 100), dark_moves=(150, 80, 80, 100),
                coords_color_light=(70, 70, 70), coords_color_dark=(220, 220, 220)
            ),
            Theme(  # Blue
                light_bg=(229, 228, 200), dark_bg=(60, 95, 135),
                light_trace=(123, 187, 227, 120), dark_trace=(43, 119, 191, 120),
                light_moves=(255, 165, 0, 100), dark_moves=(200, 120, 0, 100),
                coords_color_light=(50, 50, 50), coords_color_dark=(220, 220, 220)
            ),
            Theme(  # Grey
                light_bg=(200, 200, 200), dark_bg=(100, 100, 100),
                light_trace=(255, 255, 150, 120), dark_trace=(200, 200, 100, 120),
                light_moves=(255, 50, 50, 100), dark_moves=(200, 0, 0, 100),
                coords_color_light=(30, 30, 30), coords_color_dark=(240, 240, 240)
            ),
            Theme(  # Black/White
                light_bg=(255, 255, 255), dark_bg=(0, 0, 0),
                light_trace=(150, 150, 150, 120), dark_trace=(80, 80, 80, 120),
                light_moves=(255, 100, 100, 100), dark_moves=(200, 50, 50, 100),
                coords_color_light=(100, 100, 100), coords_color_dark=(255, 255, 255)
            ),
            Theme(  # Purple
                light_bg=(240, 220, 255), dark_bg=(100, 50, 150),
                light_trace=(255, 200, 0, 120), dark_trace=(200, 150, 0, 120),
                light_moves=(150, 0, 150, 100), dark_moves=(100, 0, 100, 100),
                coords_color_light=(50, 50, 50), coords_color_dark=(240, 240, 240)
            ),
            Theme(  # Red-Black
                light_bg=(255, 200, 200), dark_bg=(80, 0, 0),
                light_trace=(255, 255, 100, 120), dark_trace=(200, 200, 50, 120),
                light_moves=(0, 200, 0, 100), dark_moves=(0, 150, 0, 100),
                coords_color_light=(30, 30, 30), coords_color_dark=(255, 255, 255)
            ),
            Theme(  # Cyan-Blue
                light_bg=(200, 255, 255), dark_bg=(0, 50, 100),
                light_trace=(255, 0, 0, 120), dark_trace=(200, 0, 0, 120),
                light_moves=(0, 255, 255, 100), dark_moves=(0, 200, 200, 100),
                coords_color_light=(30, 30, 30), coords_color_dark=(255, 255, 255)
            ),
            Theme(  # Forest Green
                light_bg=(200, 220, 180), dark_bg=(50, 80, 40),
                light_trace=(255, 255, 0, 120), dark_trace=(200, 200, 0, 120),
                light_moves=(255, 100, 0, 100), dark_moves=(200, 80, 0, 100),
                coords_color_light=(30, 30, 30), coords_color_dark=(255, 255, 255)
            ),
            Theme(  # Classic Blue-Grey
                light_bg=(205, 210, 210), dark_bg=(110, 125, 140),
                light_trace=(255, 255, 100, 120), dark_trace=(200, 200, 50, 120),
                light_moves=(255, 0, 0, 100), dark_moves=(200, 0, 0, 100),
                coords_color_light=(30, 30, 30), coords_color_dark=(255, 255, 255)
            )
        ]

    def set_theme(self, index):
        """Sets the current theme object from the themes list."""
        if 0 <= index < len(self.themes):
            self.theme = self.themes[index]
        else:
            print(f"Warning: Theme index {index} out of bounds. Keeping current theme.")

    def change_theme(self):
        """Cycles to the next theme in the list."""
        self.idx = (self.idx + 1) % len(self.themes)
        self.set_theme(self.idx)


# --- Game Class ---
class Game:
    """Manages the overall game flow, board state, and display."""

    def __init__(self):
        self.board = Board()
        self.dragger = Dragger()
        self.config = Config()
        self.next_player = 'white'
        self.hovered_sqr = None
        self.move_history = []  # Stores historical board states and moves
        self.promoting_pawn_info = None  # Stores (pawn_obj, final_sq) when promotion is needed
        self.fifty_move_rule_counter = 0  # Counter for the 50-move rule
        self.board_flipped = False  # New: Tracks if the board is flipped
        self.white_captured = []
        self.black_captured = []

    def show_bg(self, surface):
        """Draws the chessboard background and coordinates, considering board_flipped state."""
        theme = self.config.theme
        for row in range(ROWS):
            for col in range(COLS):
                # Adjust row/col for flipped board
                display_row = row if not self.board_flipped else ROWS - 1 - row
                display_col = col if not self.board_flipped else COLS - 1 - col

                color = theme.bg.light if (display_row + display_col) % 2 == 0 else theme.bg.dark
                rect = (display_col * SQSIZE, display_row * SQSIZE, SQSIZE, SQSIZE)
                pygame.draw.rect(surface, color, rect)

                # Draw coordinates
                if display_col == 0:  # Coordinates always on the left edge of the visible board
                    color = theme.coords.light if (display_row + display_col) % 2 == 0 else theme.coords.dark
                    # For normal board, row 0 is 8, row 7 is 1. Flipped, row 0 is 1, row 7 is 8.
                    lbl_row_num = str(ROWS - row) if not self.board_flipped else str(row + 1)
                    lbl = self.config.font.render(lbl_row_num, True, color)
                    lbl_rect = lbl.get_rect(topleft=(5, 5 + display_row * SQSIZE))
                    surface.blit(lbl, lbl_rect)

                if display_row == ROWS - 1:  # Coordinates always on the bottom edge of the visible board
                    color = theme.coords.light if (display_row + display_col) % 2 == 0 else theme.coords.dark
                    # For normal board, col 0 is 'a', col 7 is 'h'. Flipped, col 0 is 'h', col 7 is 'a'.
                    lbl_col_char = Square.get_alphacol(col) if not self.board_flipped else Square.get_alphacol(
                        COLS - 1 - col)
                    lbl = self.config.font.render(lbl_col_char, True, color)
                    lbl_rect = lbl.get_rect(bottomright=(SQSIZE - 5 + display_col * SQSIZE, HEIGHT - 5))
                    surface.blit(lbl, lbl_rect)

    def show_pieces(self, surface):
        """Draws all pieces on the board, considering board_flipped state."""
        for row in range(ROWS):
            for col in range(COLS):
                if self.board.squares[row][col].has_piece():
                    piece = self.board.squares[row][col].piece
                    if piece is not self.dragger.piece:  # Don't draw the dragged piece here
                        # Adjust piece position for flipped board
                        display_row = row if not self.board_flipped else ROWS - 1 - row
                        display_col = col if not self.board_flipped else COLS - 1 - col

                        if piece.texture is None:
                            piece.set_texture()  # Re-load texture if it's missing (e.g., after deepcopy)
                        piece.texture_rect = piece.texture.get_rect(
                            center=(display_col * SQSIZE + SQSIZE // 2, display_row * SQSIZE + SQSIZE // 2))
                        surface.blit(piece.texture, piece.texture_rect)

    def show_moves(self, surface):
        """Draws highlights for possible moves of the dragged piece, considering board_flipped state."""
        if self.dragger.dragging:
            piece = self.dragger.piece
            for move in piece.moves:
                # Adjust move destination for flipped board
                display_final_row = move.final.row if not self.board_flipped else ROWS - 1 - move.final.row
                display_final_col = move.final.col if not self.board_flipped else COLS - 1 - move.final.col

                color = self.config.theme.moves.light if (
                                                                     display_final_row + display_final_col) % 2 == 0 else self.config.theme.moves.dark
                if self.board.squares[move.final.row][move.final.col].isempty():
                    center = (display_final_col * SQSIZE + SQSIZE // 2, display_final_row * SQSIZE + SQSIZE // 2)
                    pygame.draw.circle(surface, color, center, SQSIZE // 6)  # Dot for empty squares
                else:
                    center = (display_final_col * SQSIZE + SQSIZE // 2, display_final_row * SQSIZE + SQSIZE // 2)
                    pygame.draw.circle(surface, color, center, SQSIZE // 2 - 15, 4)  # Circle for capture squares

    def show_last_move(self, surface):
        """Highlights the squares of the last move, considering board_flipped state."""
        theme = self.config.theme
        if self.board.last_move:
            initial = self.board.last_move.initial
            final = self.board.last_move.final

            for pos in [initial, final]:
                # Adjust position for flipped board
                display_row = pos.row if not self.board_flipped else ROWS - 1 - pos.row
                display_col = pos.col if not self.board_flipped else COLS - 1 - pos.col

                color = theme.trace.light if (display_row + display_col) % 2 == 0 else theme.trace.dark
                rect = (display_col * SQSIZE, display_row * SQSIZE, SQSIZE, SQSIZE)
                pygame.draw.rect(surface, color, rect)

    def show_hover(self, surface):
        """Highlights the hovered square, considering board_flipped state."""
        if self.hovered_sqr:
            color = (180, 180, 180, 100)  # Light grey translucent
            # Adjust hovered square for flipped board
            display_row = self.hovered_sqr.row if not self.board_flipped else ROWS - 1 - self.hovered_sqr.row
            display_col = self.hovered_sqr.col if not self.board_flipped else COLS - 1 - self.hovered_sqr.col
            rect = (display_col * SQSIZE, display_row * SQSIZE, SQSIZE, SQSIZE)
            pygame.draw.rect(surface, color, rect, width=3)

    def show_check_indicator(self, surface):
        """Displays 'CHECK!' text above the king if it's in check, considering board_flipped state."""
        # Check only the current player's king
        if self.board.is_check(self.next_player):
            king_square = self.board.get_king_square(self.next_player)
            if king_square:
                font = pygame.font.SysFont(None, 40, bold=True)
                check_text = font.render("CHECK!", True, (255, 0, 0))  # Red text

                # Adjust king position for flipped board
                display_row = king_square.row if not self.board_flipped else ROWS - 1 - king_square.row
                display_col = king_square.col if not self.board_flipped else COLS - 1 - king_square.col

                # Position above the king
                text_x = display_col * SQSIZE + SQSIZE // 2 - check_text.get_width() // 2
                text_y = display_row * SQSIZE - 30  # Adjust Y to be above the piece

                # Draw a background rectangle for better visibility
                text_bg_rect = check_text.get_rect(
                    center=(text_x + check_text.get_width() // 2, text_y + check_text.get_height() // 2))
                text_bg_rect.inflate_ip(10, 5)  # Add padding
                pygame.draw.rect(surface, (0, 0, 0, 150), text_bg_rect,
                                 border_radius=5)  # Semi-transparent black background

                surface.blit(check_text, (text_x, text_y))

    def show_captured(self, surface):
        """Maare gaye mohron ko side panel mein behtar UI ke saath dikhata hai."""
        panel_bg_color = (40, 41, 35)  # Thoda dark grey
        pygame.draw.rect(surface, panel_bg_color, (BOARD_WIDTH, 0, PANEL_WIDTH, HEIGHT))

        font = pygame.font.SysFont('Arial', 18, bold=True)
        small_font = pygame.font.SysFont('Arial', 16)

        # --- White dwara maare gaye (Black pieces) ---
        white_header = font.render("Captured by White", True, (220, 220, 220))
        surface.blit(white_header, (BOARD_WIDTH + 15, 15))

        white_score = 0
        piece_size = 35
        padding = 10
        start_x = BOARD_WIDTH + padding
        start_y = 50
        pieces_per_row = 4

        for i, piece in enumerate(self.white_captured):
            piece.set_texture(size=piece_size)
            x = start_x + (i % pieces_per_row) * (piece_size + padding)
            y = start_y + (i // pieces_per_row) * (piece_size + padding)
            surface.blit(piece.texture, (x, y))
            white_score += piece.value

        # --- Black dwara maare gaye (White pieces) ---
        black_header = font.render("Captured by Black", True, (220, 220, 220))
        surface.blit(black_header, (BOARD_WIDTH + 15, HEIGHT // 2 - 10))

        black_score = 0
        start_y_black = HEIGHT // 2 + 25
        for i, piece in enumerate(self.black_captured):
            piece.set_texture(size=piece_size)
            x = start_x + (i % pieces_per_row) * (piece_size + padding)
            y = start_y_black + (i // pieces_per_row) * (piece_size + padding)
            surface.blit(piece.texture, (x, y))
            black_score += piece.value

        # --- Material Advantage ---
        advantage = white_score - black_score
        if advantage != 0:
            adv_text = f"Advantage: +{advantage:.1f}" if advantage > 0 else f"Advantage: {advantage:.1f}"
            adv_color = (100, 255, 100) if advantage > 0 else (255, 100, 100)

            text_adv = font.render(adv_text, True, adv_color)
            surface.blit(text_adv, (BOARD_WIDTH + 15, HEIGHT - 40))

    def add_to_history(self, move, piece, captured_piece_on_final_sq):
        """Adds the current board state and move details to the history for undo functionality."""
        history_entry = {
            'move': move,  # The Move object itself
            'piece_obj_before_move': copy.copy(piece),  # Shallow copy of the piece that moved
            'captured_piece_obj_before_move': copy.copy(
                captured_piece_on_final_sq) if captured_piece_on_final_sq else None,
            'en_passant_target_sq_before': copy.deepcopy(self.board.en_passant_target_sq),
            'last_move_before': copy.deepcopy(self.board.last_move),
            'next_player_before': self.next_player,
            'fifty_move_rule_counter_before': self.fifty_move_rule_counter,
            'white_captured': self.white_captured[:],
            'black_captured': self.black_captured[:],
        }

        # Special handling for castling: store the rook's original state
        if move.is_castling:
            rook_initial_col = 7 if move.final.col == 6 else 0  # Rook's start col for King-side/Queen-side
            rook_obj = self.board.squares[move.initial.row][rook_initial_col].piece
            if rook_obj:
                history_entry['castled_rook_obj_before_move'] = copy.copy(rook_obj)
                history_entry['castled_rook_initial_sq'] = Square(move.initial.row, rook_initial_col)

        # Special handling for en passant: the captured pawn is not on the final square of the move
        if move.is_en_passant:
            captured_pawn_row = move.initial.row
            captured_pawn_col = move.final.col  # The column of the captured pawn
            history_entry['captured_piece_obj_before_move'] = copy.copy(
                self.board.squares[captured_pawn_row][captured_pawn_col].piece)

        self.move_history.append(history_entry)

    def undo_move(self):
        """Undoes the last move, restoring the board to its previous state."""
        if not self.move_history:
            return False

        last_move_data = self.move_history.pop()

        move = last_move_data['move']
        piece_obj_before_move = last_move_data['piece_obj_before_move']
        captured_piece_obj_before_move = last_move_data['captured_piece_obj_before_move']

        # Restore the moving piece to its initial square
        self.board.squares[move.initial.row][move.initial.col].piece = piece_obj_before_move

        # Restore the piece (or make empty) on the final square
        self.board.squares[move.final.row][move.final.col].piece = captured_piece_obj_before_move

        # Restore piece's 'moved' status
        if piece_obj_before_move:
            piece_obj_before_move.moved = last_move_data['piece_obj_before_move'].moved

        # Handle en passant undo: put the captured pawn back
        if move.is_en_passant:
            captured_pawn_row = move.initial.row
            captured_pawn_col = move.final.col
            self.board.squares[captured_pawn_row][captured_pawn_col].piece = captured_piece_obj_before_move

        # Restore en passant target square and last move
        self.board.en_passant_target_sq = last_move_data['en_passant_target_sq_before']
        self.board.last_move = last_move_data['last_move_before']

        # Handle castling undo: move the rook back to its original square
        if move.is_castling:
            castled_rook_obj_before_move = last_move_data['castled_rook_obj_before_move']
            castled_rook_initial_sq = last_move_data['castled_rook_initial_sq']

            if castled_rook_obj_before_move and castled_rook_initial_sq:
                # Determine current position of the rook after king's castling move
                current_rook_col = 5 if move.final.col == 6 else 3
                self.board.squares[move.initial.row][current_rook_col].piece = None  # Clear rook's castled position

                # Place rook back to its original position
                self.board.squares[castled_rook_initial_sq.row][
                    castled_rook_initial_sq.col].piece = castled_rook_obj_before_move
                if castled_rook_obj_before_move:
                    castled_rook_obj_before_move.moved = last_move_data['castled_rook_obj_before_move'].moved

        self.next_player = last_move_data['next_player_before']
        self.fifty_move_rule_counter = last_move_data['fifty_move_rule_counter_before']
        self.white_captured = last_move_data['white_captured']
        self.black_captured = last_move_data['black_captured']

        # Recalculate moves for all pieces on the board for the current turn
        for r in range(ROWS):
            for c in range(COLS):
                if self.board.squares[r][c].has_piece():
                    piece_on_board = self.board.squares[r][c].piece
                    # Pass validate_check=True so moves are filtered for self-check
                    self.board.calc_moves(piece_on_board, r, c, validate_check=True)

                    # If the undone move led to a promotion screen, clear that state
        self.promoting_pawn_info = None

        return True

    def next_turn(self):
        """Switches the current player."""
        self.next_player = 'white' if self.next_player == 'black' else 'black'
        # self.board_flipped = not self.board_flipped # Uncomment for auto-flip

    def set_hover(self, row, col):
        """Sets the currently hovered square for visual highlighting."""
        if Square.in_range(row, col):
            self.hovered_sqr = self.board.squares[row][col]
        else:
            self.hovered_sqr = None

    def change_theme(self):
        """Triggers theme change in the configuration."""
        self.config.change_theme()

    def play_sound(self, captured=False):
        """Plays the appropriate sound for a move or capture."""
        if captured:
            self.config.capture_sound.play()
        else:
            self.config.move_sound.play()

    def reset(self):
        """Resets the game to its initial state."""
        self.__init__()

    def promote_pawn(self, pawn_obj, final_sq, promotion_choice):
        """Promotes a pawn to the chosen piece type."""
        color = pawn_obj.color
        new_piece = None
        if promotion_choice == 'queen':
            new_piece = Queen(color)
        elif promotion_choice == 'rook':
            new_piece = Rook(color)
        elif promotion_choice == 'bishop':
            new_piece = Bishop(color)
        elif promotion_choice == 'knight':
            new_piece = Knight(color)

        if new_piece:
            # Place the new piece on the board at the promotion square
            self.board.squares[final_sq.row][final_sq.col].piece = new_piece
            new_piece.moved = True  # Mark the new piece as moved
            self.promoting_pawn_info = None  # Clear promotion state

            # Recalculate moves for all pieces after promotion as board state changed significantly
            for r in range(ROWS):
                for c in range(COLS):
                    if self.board.squares[r][c].has_piece():
                        piece_on_board = self.board.squares[r][c].piece
                        self.board.calc_moves(piece_on_board, r, c, validate_check=True)


class Main:
    """Main class to run the Pygame application."""

    def __init__(self):
        pygame.init()
        self._initialize_mixer()

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption('Chess Master')

        self.show_start_screen()

        self.game = Game()
        self.mainloop()

    def _initialize_mixer(self):
        """Initializes the Pygame mixer for sounds."""
        try:
            # Attempt to pre-initialize mixer for better compatibility
            pygame.mixer.pre_init(44100, -16, 2, 512)
            pygame.mixer.init()
        except pygame.error as e:
            print(f"Warning: Could not initialize pygame mixer: {e}. Sounds will be disabled.")
            # If pre-init fails, try basic init (might still fail on some systems)
            try:
                pygame.mixer.init()
            except pygame.error as e_fallback:
                print(f"Fallback mixer init also failed: {e_fallback}. Sounds are completely disabled.")

    def show_start_screen(self):
        """Displays the initial start screen with game title and credits."""
        title_font = pygame.font.SysFont('Arial', 72, bold=True)
        info_font = pygame.font.SysFont('Arial', 28)
        button_font = pygame.font.SysFont('Arial', 32, bold=True)

        base_dir = Path(__file__).parent
        bg_path = base_dir / 'assets' / 'images' / 'background.jpg'
        logo_path = base_dir / 'assets' / 'images' / 'R.jpeg'

        bg_image = None
        try:
            if bg_path.exists():
                bg_image = pygame.image.load(str(bg_path))
                bg_image = pygame.transform.scale(bg_image, (WIDTH, HEIGHT))
            else:
                raise FileNotFoundError  # Trigger fallback
        except Exception as e:
            print(f"Background image not found or failed to load from {bg_path}: {e}. Creating fallback.")
            bg_image = pygame.Surface((WIDTH, HEIGHT))
            colors = [(234, 235, 200), (119, 154, 88)]
            for row in range(8):
                for col in range(8):
                    pygame.draw.rect(bg_image, colors[(row + col) % 2],
                                     (col * WIDTH // 8, row * HEIGHT // 8, WIDTH // 8, HEIGHT // 8))

        logo = None
        try:
            if logo_path.exists():
                logo = pygame.image.load(str(logo_path))
                logo_width = 300
                aspect_ratio = logo.get_height() / logo.get_width()
                logo_height = int(logo_width * aspect_ratio)
                logo = pygame.transform.scale(logo, (logo_width, logo_height))
            else:
                print(f"Logo image not found at {logo_path}. Using placeholder.")
                raise FileNotFoundError  # Trigger fallback
        except Exception as e:
            print(f"Could not load logo: {e}. Using placeholder instead.")
            logo = pygame.Surface((300, 200))
            logo.fill((80, 120, 200))
            font = pygame.font.SysFont('Arial', 24)
            text = font.render("LOGO", True, (255, 255, 255))
            logo.blit(text, (150 - text.get_width() // 2, 100 - text.get_height() // 2))

        button_rect = pygame.Rect(WIDTH // 2 - 125, HEIGHT - 180, 250, 60)
        button_color = (70, 160, 70)
        button_hover_color = (90, 180, 90)

        waiting = True
        clock = pygame.time.Clock()

        while waiting:
            mouse_pos = pygame.mouse.get_pos()
            button_current_color = button_hover_color if button_rect.collidepoint(mouse_pos) else button_color

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if button_rect.collidepoint(event.pos):
                        waiting = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        waiting = False

            self.screen.blit(bg_image, (0, 0))

            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 128))
            self.screen.blit(overlay, (0, 0))

            title = title_font.render("CHESS MASTER", True, (255, 215, 0))
            title_shadow = title_font.render("CHESS MASTER", True, (0, 0, 0))
            self.screen.blit(title_shadow, (WIDTH // 2 - title.get_width() // 2 + 3, 53))
            self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

            if logo:
                logo_rect = pygame.Rect(WIDTH // 2 - logo.get_width() // 2, 150, logo.get_width(), logo.get_height())
                pygame.draw.rect(self.screen, (60, 60, 70), logo_rect.inflate(10, 10), border_radius=5)
                pygame.draw.rect(self.screen, (100, 100, 110), logo_rect, 3, border_radius=5)
                self.screen.blit(logo, (WIDTH // 2 - logo.get_width() // 2, 150))

            name = info_font.render("Mohd Asad Alam & Prince Kumar ", True, (220, 220, 220))
            course = info_font.render("BScIT 3rd Year • Batch 2", True, (200, 200, 200))
            student_id = info_font.render("Student ID: 445-11942 & 445-12445", True, (200, 200, 200))

            # Position based on whether logo was loaded or not
            base_y_offset = 170 + (logo.get_height() if logo else 200)

            self.screen.blit(name, (WIDTH // 2 - name.get_width() // 2, base_y_offset))
            self.screen.blit(course, (WIDTH // 2 - course.get_width() // 2, base_y_offset + 40))
            self.screen.blit(student_id, (WIDTH // 2 - student_id.get_width() // 2, base_y_offset + 70))

            pygame.draw.rect(self.screen, button_current_color, button_rect, border_radius=10)
            pygame.draw.rect(self.screen, (40, 100, 40), button_rect, 3, border_radius=10)
            start_text = button_font.render("START GAME", True, (255, 255, 255))
            self.screen.blit(start_text, (button_rect.centerx - start_text.get_width() // 2,
                                          button_rect.centery - start_text.get_height() // 2))

            footer = info_font.render("Press ENTER or click START to begin", True, (150, 150, 150))
            self.screen.blit(footer, (WIDTH // 2 - footer.get_width() // 2, HEIGHT - 50))

            pygame.display.flip()
            clock.tick(60)

    def reset_game_and_loop(self):
        """Resets the game state and restarts the mainloop."""
        self.game.reset()
        self.mainloop()

    def display_end_message(self, screen, message):
        """Displays game over messages (checkmate, stalemate, draw)."""
        font = pygame.font.SysFont(None, 48, bold=True)
        text = font.render(message, True, (255, 0, 0))
        text_rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50))

        # Create a semi-transparent background for the message
        overlay = pygame.Surface((text.get_width() + 40, text.get_height() + 100), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        overlay_rect = overlay.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20))  # Centered below message text
        screen.blit(overlay, overlay_rect)

        screen.blit(text, text_rect)

        restart_font = pygame.font.SysFont(None, 36)
        restart_text = restart_font.render("Press 'R' to Restart", True, (255, 255, 255))
        restart_rect = restart_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20))
        screen.blit(restart_text, restart_rect)
        pygame.display.update()

    def display_promotion_options(self, screen, pawn_color):
        """Displays the pawn promotion choice screen."""
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        font = pygame.font.SysFont(None, 40, bold=True)
        message_text = font.render(f"Promote Pawn to (Press Key):", True, (255, 255, 255))
        message_rect = message_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 150))
        screen.blit(message_text, message_rect)

        options = [
            ("Q", "Queen"),
            ("R", "Rook"),
            ("B", "Bishop"),
            ("N", "Knight")
        ]

        y_offset = -80
        for key, name in options:
            option_text = font.render(f"{key} - {name}", True, (255, 215, 0))
            option_rect = option_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y_offset))
            screen.blit(option_text, option_rect)
            y_offset += 40

        # Display images of the promotion pieces (always use white pieces as requested)
        piece_y = HEIGHT // 2 + 100
        total_width_of_pieces = len(options) * (SQSIZE // 1.5 + 20)  # Total width plus spacing
        piece_x_start = WIDTH // 2 - total_width_of_pieces / 2 + (SQSIZE // 1.5) / 2  # Centered start point

        base_dir = Path(__file__).parent  # Get base directory for relative paths
        for i, (key, piece_name) in enumerate(options):
            piece_type = piece_name.lower()
            # Always load white pieces for promotion display as requested
            piece_texture_path = base_dir / 'assets' / 'images' / f'white_{piece_type}.png'
            try:
                piece_img = pygame.image.load(str(piece_texture_path))
                piece_img = pygame.transform.scale(piece_img, (int(SQSIZE // 1.5), int(SQSIZE // 1.5)))
                img_rect = piece_img.get_rect(center=(piece_x_start + i * (int(SQSIZE // 1.5) + 20), piece_y))
                screen.blit(piece_img, img_rect)
            except pygame.error as e:
                print(f"Error loading promotion piece texture {piece_texture_path}: {e}")
                # Fallback to a grey square with key letter
                fallback_rect = pygame.Rect(piece_x_start + i * (int(SQSIZE // 1.5) + 20) - (int(SQSIZE // 3)),
                                            piece_y - (int(SQSIZE // 3)), int(SQSIZE // 1.5), int(SQSIZE // 1.5))
                pygame.draw.rect(screen, (100, 100, 100), fallback_rect)
                fallback_font = pygame.font.SysFont(None, 20)
                fallback_text = fallback_font.render(key, True, (255, 255, 255))
                screen.blit(fallback_text, fallback_text.get_rect(center=fallback_rect.center))

        pygame.display.flip()

    def mainloop(self):
        """Main game loop for event handling and rendering."""
        screen = self.screen
        game = self.game
        board = self.game.board
        dragger = self.game.dragger

        running = True  # Controls if the main Pygame window is open
        end_game_active = False  # True when game is over (checkmate, stalemate, draw)
        end_message = None  # Stores message for checkmate/stalemate/draw
        is_promoting = False  # Flag to indicate if pawn promotion UI is active

        try:
            while running:
                # --- Game End State Handling ---
                if end_game_active:  # If game is over, just display message and wait for input
                    self.display_end_message(screen, end_message)
                    for event in pygame.event.get():
                        if event.type == pygame.QUIT:
                            running = False  # Truly quit the loop
                        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                            self.reset_game_and_loop()
                            return  # Exit current mainloop to restart
                    pygame.time.Clock().tick(30)  # Limit FPS while waiting for input on end screen
                    continue  # Skip normal game logic, just process end-game events

                # --- Pawn Promotion UI Handling ---
                if is_promoting:
                    self.display_promotion_options(screen, game.promoting_pawn_info[0].color)
                    for event in pygame.event.get():
                        if event.type == pygame.QUIT:
                            running = False
                        elif event.type == pygame.KEYDOWN:  # Correctly check for KEYDOWN event
                            promotion_choice = None
                            if event.key == pygame.K_q:
                                promotion_choice = 'queen'
                            elif event.key == pygame.K_r:
                                promotion_choice = 'rook'
                            elif event.key == pygame.K_b:
                                promotion_choice = 'bishop'
                            elif event.key == pygame.K_n:
                                promotion_choice = 'knight'  # Use K_n for Knight

                            if promotion_choice:  # If a valid promotion key was pressed
                                pawn_obj, final_sq = game.promoting_pawn_info
                                game.promote_pawn(pawn_obj, final_sq, promotion_choice)
                                is_promoting = False  # Exit promotion state

                                # After promotion, check for game end conditions
                                color_to_check_for_end = game.next_player  # Player who is about to move next
                                if board.is_checkmate(color_to_check_for_end):
                                    end_message = f"Checkmate! {color_to_check_for_end.upper()} loses. Press 'R' to restart."
                                    end_game_active = True  # Activate end game state
                                elif board.is_stalemate(color_to_check_for_end):
                                    end_message = "Stalemate! Draw. Press 'R' to restart."
                                    end_game_active = True  # Activate end game state
                                else:
                                    game.next_turn()  # Only change turn if not checkmate/stalemate immediately after promotion

                                # Redraw board after promotion and turn change
                                game.show_bg(screen)
                                game.show_last_move(screen)
                                game.show_moves(screen)
                                game.show_pieces(screen)
                                game.show_hover(screen)
                                game.show_check_indicator(screen)  # Display check indicator after promotion
                                game.show_captured(screen)
                                pygame.display.update()

                                # If game ended right after promotion, the outer loop will catch end_game_active
                                # and enter the end_game_active branch in the next iteration.
                    continue  # Skip normal game loop if promoting

                # --- Normal Game Loop Rendering ---
                game.show_bg(screen)
                game.show_last_move(screen)
                game.show_moves(screen)
                game.show_pieces(screen)
                game.show_hover(screen)
                game.show_check_indicator(screen)  # Display check indicator here
                game.show_captured(screen)

                if dragger.dragging:
                    dragger.update_blit(screen)

                # --- Event Handling ---
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False

                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_t:  # Change theme
                            game.change_theme()
                        if event.key == pygame.K_r:  # Reset game
                            self.reset_game_and_loop()
                            return
                        if event.key == pygame.K_z:  # Undo move
                            if game.undo_move():
                                end_game_active = False  # Clear end game state on undo
                                end_message = None  # Clear end message on undo
                        if event.key == pygame.K_f:  # Flip board
                            game.board_flipped = not game.board_flipped


                    elif event.type == pygame.MOUSEBUTTONDOWN:
                        if end_game_active:  # Prevent interaction if game ended
                            continue
                        dragger.update_mouse(event.pos)
                        if dragger.mouseX < BOARD_WIDTH:
                            # Adjust clicked row/col based on board flipped state for internal logic
                            clicked_row = (dragger.mouseY // SQSIZE) if not game.board_flipped else (
                                        ROWS - 1 - dragger.mouseY // SQSIZE)
                            clicked_col = (dragger.mouseX // SQSIZE) if not game.board_flipped else (
                                        COLS - 1 - dragger.mouseX // SQSIZE)

                            if Square.in_range(clicked_row, clicked_col):
                                if board.squares[clicked_row][clicked_col].has_piece():
                                    piece = board.squares[clicked_row][clicked_col].piece
                                    if piece.color == game.next_player:  # Only pick up piece of current player
                                        board.calc_moves(piece, clicked_row, clicked_col, validate_check=True)
                                        dragger.save_initial(clicked_row, clicked_col)  # Save logical coords
                                        dragger.drag_piece(piece)

                    elif event.type == pygame.MOUSEMOTION:
                        if end_game_active:  # Prevent interaction if game ended
                            continue

                        dragger.update_mouse(event.pos)
                        if dragger.mouseX < BOARD_WIDTH:
                            motion_row = (dragger.mouseY // SQSIZE) if not game.board_flipped else (
                                        ROWS - 1 - dragger.mouseY // SQSIZE)
                            motion_col = (dragger.mouseX // SQSIZE) if not game.board_flipped else (
                                        COLS - 1 - dragger.mouseX // SQSIZE)

                            game.set_hover(motion_row, motion_col)

                    elif event.type == pygame.MOUSEBUTTONUP:
                        if end_game_active:  # Prevent interaction if game ended
                            continue
                        if dragger.dragging:
                            dragger.update_mouse(event.pos)
                            if dragger.mouseX < BOARD_WIDTH:
                                # Convert released screen coordinates to board row/col
                                released_row = (dragger.mouseY // SQSIZE) if not game.board_flipped else (
                                            ROWS - 1 - dragger.mouseY // SQSIZE)
                                released_col = (dragger.mouseX // SQSIZE) if not game.board_flipped else (
                                            COLS - 1 - dragger.mouseX // SQSIZE)

                                initial_sq = Square(dragger.initial_row, dragger.initial_col)
                                final_sq_at_release = Square(released_row, released_col)

                                if Square.in_range(released_row, released_col):
                                    captured_piece_actual = board.squares[final_sq_at_release.row][
                                        final_sq_at_release.col].piece

                                    is_en_passant_move = False
                                    is_castling_move = False

                                    if isinstance(dragger.piece, Pawn) and abs(
                                            final_sq_at_release.col - initial_sq.col) != 0 and \
                                            board.squares[final_sq_at_release.row][final_sq_at_release.col].isempty():
                                        is_en_passant_move = True
                                        captured_pawn_row = initial_sq.row
                                        captured_pawn_col = final_sq_at_release.col
                                        captured_piece_actual = board.squares[captured_pawn_row][
                                            captured_pawn_col].piece

                                    elif isinstance(dragger.piece, King) and abs(
                                            initial_sq.col - final_sq_at_release.col) == 2:
                                        is_castling_move = True
                                        if final_sq_at_release.col > initial_sq.col:
                                            rook_obj_for_move = board.squares[initial_sq.row][7].piece
                                        else:
                                            rook_obj_for_move = board.squares[initial_sq.row][0].piece
                                        captured_piece_actual = rook_obj_for_move

                                    move = Move(initial_sq, final_sq_at_release,
                                                captured_piece=captured_piece_actual,
                                                is_en_passant=is_en_passant_move,
                                                is_castling=is_castling_move
                                                )

                                    if move in dragger.piece.moves:  # Check if the move is legal

                                        if captured_piece_actual:
                                            if captured_piece_actual.color == 'white':
                                                game.black_captured.append(captured_piece_actual)
                                            else:
                                                game.white_captured.append(captured_piece_actual)

                                        game.add_to_history(move, dragger.piece, board.squares[final_sq_at_release.row][
                                            final_sq_at_release.col].piece)

                                        board.move(dragger.piece, move)
                                        board.set_en_passant_target_square(move)

                                        game.play_sound(captured_piece_actual is not None and not is_castling_move)

                                        if isinstance(dragger.piece, Pawn) or captured_piece_actual:
                                            game.fifty_move_rule_counter = 0
                                        else:
                                            game.fifty_move_rule_counter += 1

                                        if game.fifty_move_rule_counter >= 100:
                                            end_message = "Its Draw (50-Move Rule). Press 'R' to restart."
                                            end_game_active = True

                                        if isinstance(dragger.piece, Pawn) and dragger.piece.is_promotion_rank(
                                                move.final.row):
                                            is_promoting = True
                                            game.promoting_pawn_info = (dragger.piece, move.final)
                                        else:
                                            game.next_turn()

                                        if not is_promoting:
                                            color_to_check_for_end = game.next_player
                                            if board.is_checkmate(color_to_check_for_end):
                                                end_message = f"Checkmate! {color_to_check_for_end.upper()} loses. Press 'R' to restart."
                                                end_game_active = True
                                            elif board.is_stalemate(color_to_check_for_end):
                                                end_message = "Stalemate! Draw. Press 'R' to restart."
                                                end_game_active = True

                                            for r in range(ROWS):
                                                for c in range(COLS):
                                                    if board.squares[r][c].has_piece():
                                                        piece_on_board = board.squares[r][c].piece
                                                        board.calc_moves(piece_on_board, r, c, validate_check=True)

                                dragger.undrag_piece()

                pygame.display.update()

        except Exception as e:
            import traceback
            print(f"An unexpected error occurred: {e}")

            traceback.print_exc()
        finally:
            pygame.quit()
            sys.exit()


if __name__ == '__main__':
    Main()
