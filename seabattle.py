import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# Размер поля
BOARD_SIZE = 6

class SeaBattle:
    def __init__(self):
        self.reset_game()
    
    def reset_game(self):
        self.player_board = [['🌊' for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.bot_board = [['🌊' for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.bot_ships = []
        self.player_ships = []
        self.setup_bot_ships()
        self.game_active = False
        self.player_turn = True
    
    def setup_bot_ships(self):
        # Размещаем корабли бота (1 корабль на 3 клетки, 2 на 2 клетки, 4 на 1 клетку)
        ships = [3, 2, 2, 1, 1, 1, 1]
        
        for ship_size in ships:
            placed = False
            while not placed:
                horizontal = random.choice([True, False])
                if horizontal:
                    x = random.randint(0, BOARD_SIZE - 1)
                    y = random.randint(0, BOARD_SIZE - ship_size)
                else:
                    x = random.randint(0, BOARD_SIZE - ship_size)
                    y = random.randint(0, BOARD_SIZE - 1)
                
                # Проверяем можно ли разместить корабль
                can_place = True
                for i in range(ship_size):
                    if horizontal:
                        check_x, check_y = x, y + i
                    else:
                        check_x, check_y = x + i, y
                    
                    # Проверяем соседние клетки
                    for dx in [-1, 0, 1]:
                        for dy in [-1, 0, 1]:
                            nx, ny = check_x + dx, check_y + dy
                            if 0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE:
                                if self.bot_board[nx][ny] != '🌊':
                                    can_place = False
                                    break
                
                if can_place:
                    ship_cells = []
                    for i in range(ship_size):
                        if horizontal:
                            self.bot_board[x][y + i] = '🚢'
                            ship_cells.append((x, y + i))
                        else:
                            self.bot_board[x + i][y] = '🚢'
                            ship_cells.append((x + i, y))
                    self.bot_ships.append(ship_cells)
                    placed = True
    
    def setup_player_ships(self, ship_placements):
        """Размещение кораблей игрока"""
        self.player_ships = []
        for ship in ship_placements:
            ship_cells = []
            for x, y in ship:
                self.player_board[x][y] = '🚢'
                ship_cells.append((x, y))
            self.player_ships.append(ship_cells)
    
    def player_attack(self, x: int, y: int) -> str:
        """Ход игрока"""
        if not (0 <= x < BOARD_SIZE and 0 <= y < BOARD_SIZE):
            return "Неверные координаты!"
        
        if self.bot_board[x][y] in ['💥', '❌']:
            return "Вы уже стреляли в эту клетку!"
        
        if self.bot_board[x][y] == '🚢':
            self.bot_board[x][y] = '💥'
            # Проверяем потоплен ли корабль
            for ship in self.bot_ships:
                if (x, y) in ship:
                    if all(self.bot_board[cell[0]][cell[1]] == '💥' for cell in ship):
                        for cell_x, cell_y in ship:
                            self.bot_board[cell_x][cell_y] = '🔥'  # Помечаем потопленный корабль
                        return "Потопил! 🎯"
            return "Попал! ✅"
        else:
            self.bot_board[x][y] = '❌'
            return "Мимо! ❌"
    
    def bot_attack(self) -> tuple:
        """Ход бота"""
        # Простой ИИ: сначала ищет раненые корабли, потом случайные ходы
        potential_targets = []
        
        # Ищем раненые корабли
        for x in range(BOARD_SIZE):
            for y in range(BOARD_SIZE):
                if self.player_board[x][y] == '💥':
                    # Проверяем соседние клетки
                    for dx, dy in [(0,1), (1,0), (0,-1), (-1,0)]:
                        nx, ny = x + dx, y + dy
                        if (0 <= nx < BOARD_SIZE and 0 <= ny < BOARD_SIZE and 
                            self.player_board[nx][ny] not in ['💥', '❌', '🔥']):
                            potential_targets.append((nx, ny))
        
        if not potential_targets:
            # Случайные ходы
            for x in range(BOARD_SIZE):
                for y in range(BOARD_SIZE):
                    if self.player_board[x][y] not in ['💥', '❌', '🔥']:
                        potential_targets.append((x, y))
        
        if potential_targets:
            x, y = random.choice(potential_targets)
            
            if self.player_board[x][y] == '🚢':
                self.player_board[x][y] = '💥'
                # Проверяем потоплен ли корабль
                for ship in self.player_ships:
                    if (x, y) in ship:
                        if all(self.player_board[cell[0]][cell[1]] == '💥' for cell in ship):
                            for cell_x, cell_y in ship:
                                self.player_board[cell_x][cell_y] = '🔥'
                            return x, y, "Бот потопил ваш корабль! 💀"
                return x, y, "Бот попал в ваш корабль! ⚠️"
            else:
                self.player_board[x][y] = '❌'
                return x, y, "Бот промахнулся! 😅"
        
        return -1, -1, "Ошибка"
    
    def check_game_over(self) -> str:
        """Проверка окончания игры"""
        player_won = all(
            self.bot_board[x][y] in ['💥', '🔥'] 
            for ship in self.bot_ships for x, y in ship
        )
        
        bot_won = all(
            self.player_board[x][y] in ['💥', '🔥'] 
            for ship in self.player_ships for x, y in ship
        )
        
        if player_won:
            return "player"
        elif bot_won:
            return "bot"
        return ""
    
    def get_player_board(self):
        return self.player_board
    
    def get_bot_board(self, hide_ships=True):
        """Возвращает поле бота (скрывая неподбитые корабли)"""
        if hide_ships:
            display_board = [row[:] for row in self.bot_board]
            for x in range(BOARD_SIZE):
                for y in range(BOARD_SIZE):
                    if display_board[x][y] == '🚢':
                        display_board[x][y] = '🌊'
            return display_board
        return self.bot_board

# Глобальный словарь для хранения игр
games = {}

def create_board_keyboard(board_type: str, game_id: str):
    """Создает клавиатуру для игрового поля"""
    keyboard = []
    for i in range(BOARD_SIZE):
        row = []
        for j in range(BOARD_SIZE):
            if board_type == "attack":
                callback_data = f"attack_{game_id}_{i}_{j}"
            else:
                callback_data = f"view_{game_id}"
            row.append(InlineKeyboardButton("🎯", callback_data=callback_data))
        keyboard.append(row)
    
    # Добавляем кнопки управления
    keyboard.append([
        InlineKeyboardButton("🔄 Новая игра", callback_data=f"new_{game_id}"),
        InlineKeyboardButton("📊 Статус", callback_data=f"status_{game_id}")
    ])
    
    return InlineKeyboardMarkup(keyboard)

def board_to_string(board, title: str) -> str:
    """Преобразует поле в строку для отображения"""
    result = f"**{title}**\n"
    result += "   " + "".join([f"{i+1:2}" for i in range(BOARD_SIZE)]) + "\n"
    
    for i in range(BOARD_SIZE):
        result += f"{chr(65+i)}  "
        for j in range(BOARD_SIZE):
            result += board[i][j] + " "
        result += "\n"
    
    return result

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user_id = update.effective_user.id
    
    # Создаем новую игру
    games[user_id] = SeaBattle()
    game = games[user_id]
    
    # Автоматически размещаем корабли игрока для простоты
    player_ships = [
        [(0,0), (0,1), (0,2)],  # корабль на 3 клетки
        [(2,0), (2,1)],         # корабль на 2 клетки
        [(4,0), (4,1)],         # корабль на 2 клетки
        [(1,4)], [(3,3)], [(5,5)], [(2,5)]  # корабли на 1 клетку
    ]
    game.setup_player_ships(player_ships)
    game.game_active = True
    
    welcome_text = (
        "🎯 *Морской Бой* 🎯\n\n"
        "Добро пожаловать в игру! Ваши корабли уже расставлены.\n"
        "Нажимайте на клетки на поле бота, чтобы сделать ход!\n\n"
        "Обозначения:\n"
        "🌊 - море\n🚢 - ваш корабль\n💥 - попадание\n❌ - промах\n🔥 - потопленный корабль"
    )
    
    # Показываем оба поля
    display_text = welcome_text + "\n\n"
    display_text += board_to_string(game.get_player_board(), "Ваше поле:")
    display_text += "\n" + board_to_string(game.get_bot_board(), "Поле бота:")
    
    keyboard = create_board_keyboard("attack", user_id)
    
    if update.message:
        await update.message.reply_text(display_text, reply_markup=keyboard, parse_mode='Markdown')
    else:
        await update.callback_query.edit_message_text(display_text, reply_markup=keyboard, parse_mode='Markdown')

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий на кнопки"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    data = query.data.split('_')
    
    if user_id not in games:
        await query.edit_message_text("Игра не найдена! Начните новую игру с /start")
        return
    
    game = games[user_id]
    
    if data[0] == "attack" and game.game_active and game.player_turn:
        # Ход игрока
        x, y = int(data[2]), int(data[3])
        result = game.player_attack(x, y)
        
        # Проверяем конец игры
        winner = game.check_game_over()
        if winner == "player":
            display_text = "🎉 *Поздравляю! Вы выиграли!* 🎉\n\n"
            display_text += board_to_string(game.get_player_board(), "Ваше поле:")
            display_text += "\n" + board_to_string(game.get_bot_board(hide_ships=False), "Поле бота:")
            game.game_active = False
            keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🔄 Новая игра", callback_data=f"new_{user_id}")]])
            await query.edit_message_text(display_text, reply_markup=keyboard, parse_mode='Markdown')
            return
        
        # Ход бота
        if "Мимо" in result or "Потопил" in result:
            bot_x, bot_y, bot_result = game.bot_attack()
            
            # Проверяем конец игры после хода бота
            winner = game.check_game_over()
            if winner == "bot":
                display_text = "💀 *Бот выиграл!* 💀\n\n"
                display_text += board_to_string(game.get_player_board(), "Ваше поле:")
                display_text += "\n" + board_to_string(game.get_bot_board(hide_ships=False), "Поле бота:")
                game.game_active = False
                keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🔄 Новая игра", callback_data=f"new_{user_id}")]])
                await query.edit_message_text(display_text, reply_markup=keyboard, parse_mode='Markdown')
                return
        
        # Обновляем отображение
        display_text = f"*Результат вашего хода:* {result}\n"
        if "Мимо" in result or "Потопил" in result:
            display_text += f"*Ход бота:* {bot_result}\n\n"
        
        display_text += board_to_string(game.get_player_board(), "Ваше поле:")
        display_text += "\n" + board_to_string(game.get_bot_board(), "Поле бота:")
        
        keyboard = create_board_keyboard("attack", user_id)
        await query.edit_message_text(display_text, reply_markup=keyboard, parse_mode='Markdown')
    
    elif data[0] == "new":
        # Новая игра
        await start(update, context)
    
    elif data[0] == "status":
        # Показать статус
        display_text = "📊 *Статус игры*\n\n"
        display_text += board_to_string(game.get_player_board(), "Ваше поле:")
        display_text += "\n" + board_to_string(game.get_bot_board(), "Поле бота:")
        
        keyboard = create_board_keyboard("attack", user_id)
        await query.edit_message_text(display_text, reply_markup=keyboard, parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = (
        "🎯 *Морской Бой - Помощь* 🎯\n\n"
        "Правила игры:\n"
        "• Вы и бот расставляете корабли на полях 6x6\n"
        "• По очереди стреляете по клеткам противника\n"
        "• Цель - первым потопить все корабли противника\n\n"
        "Команды:\n"
        "/start - Начать новую игру\n"
        "/help - Показать эту справку\n\n"
        "Обозначения:\n"
        "🌊 - море/неизвестная клетка\n"
        "🚢 - ваш корабль\n" 
        "💥 - попадание\n"
        "❌ - промах\n"
        "🔥 - потопленный корабль"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')

def main():
    """Основная функция"""
    # Вставьте ваш токен от @BotFather
    BOT_TOKEN = "8495863738:AAGp_f6eAB9wWmb2b_e1enSaP0thzNpdZ-Q"
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CallbackQueryHandler(button_handler))
    
    print("Бот запущен...")
    application.run_polling()

if __name__ == '__main__':
    main()
