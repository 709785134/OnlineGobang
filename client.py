import pygame as pg
import socket
import json
import threading
import os

# 客户端配置
HOST = input("输入服务器IP (默认127.0.0.1): ").strip() or '127.0.0.1'  # 服务器地址
PORT = 9999

# 全局变量
board = [[' '] * 15 for _ in range(15)]
current_player = 0
my_player = None
game_over = False
game_started = False  # 游戏是否开始
request_pending = False  # 是否有待确认的请求
request_type = None  # 请求类型 ('start', 'end')
request_from = None  # 请求发起方
lock = threading.Lock()

def receive_updates(client_socket):
    global board, current_player, my_player, game_over, game_started, request_pending, request_type, request_from
    buffer = ''
    while True:
        try:
            data = client_socket.recv(1024)
            if not data:
                break
            buffer += data.decode('utf-8')
            while '\n' in buffer:
                msg_str, buffer = buffer.split('\n', 1)
                msg = json.loads(msg_str)
                print(f"Received: {msg}")
                with lock:
                    if msg['type'] == 'start':
                        my_player = msg['player']
                        print(f"你是玩家 {my_player}")
                    elif msg['type'] == 'update':
                        board = msg['board']
                        current_player = msg['current_player']
                        if msg['win']:
                            game_over = True
                            game_started = False
                            print("游戏结束")
                    elif msg['type'] == 'game_request':
                        # 收到游戏请求（开始或结束）
                        request_pending = True
                        request_type = msg['request_type']
                        request_from = msg['from']
                        print(f"收到{request_type}请求，来自玩家{request_from}")
                    elif msg['type'] == 'game_start':
                        # 游戏开始
                        game_started = True
                        game_over = False
                        board = [[' '] * 15 for _ in range(15)]
                        current_player = 0
                        request_pending = False
                        print("游戏开始")
                    elif msg['type'] == 'game_end':
                        # 游戏结束
                        game_started = False
                        game_over = True
                        board = [[' '] * 15 for _ in range(15)]
                        current_player = 0
                        request_pending = False
                        print("游戏结束")
                    elif msg['type'] == 'request_rejected':
                        # 请求被拒绝
                        request_pending = False
                        request_type = None
                        request_from = None
                        print("请求被拒绝")
        except Exception as e:
            print(f"Receive error: {e}")
            break

# 按钮类
class Button:
    def __init__(self, text, x, y, width=100, height=40):
        self.rect = pg.Rect(x, y, width, height)
        self.text = text
        self.color = (100, 100, 100)
        self.hover_color = (150, 150, 150)
        self.text_color = (255, 255, 255)
        self.is_hovered = False

    def draw(self, screen):
        color = self.hover_color if self.is_hovered else self.color
        pg.draw.rect(screen, color, self.rect)
        pg.draw.rect(screen, (0, 0, 0), self.rect, 2)
        
        text_surf = font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def check_hover(self, pos):
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered

    def check_click(self, pos, event):
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            return self.rect.collidepoint(pos)
        return False

def main():
    global my_player, current_player, game_over, game_started, request_pending, request_type, request_from
    pg.init()
    clock = pg.time.Clock()
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    black = pg.image.load("data/chess_black.png").convert_alpha()
    white = pg.image.load("data/chess_white.png").convert_alpha()
    background = pg.image.load("data/bg.png").convert_alpha()
    pg.display.set_caption("网络五子棋")

    # 创建按钮
    start_button = Button("开始游戏", WIDTH - 150, 50, 120, 40)
    end_button = Button("结束游戏", WIDTH - 150, 100, 120, 40)
    confirm_button = Button("确认", WIDTH - 150, 200, 100, 40)
    reject_button = Button("拒绝", WIDTH - 150, 250, 100, 40)

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((HOST, PORT))

    threading.Thread(target=receive_updates, args=(client_socket,)).start()

    going = True
    while going:
        screen.blit(background, (0, 0))
        
        # 绘制按钮
        start_button.check_hover(pg.mouse.get_pos())
        end_button.check_hover(pg.mouse.get_pos())
        confirm_button.check_hover(pg.mouse.get_pos())
        reject_button.check_hover(pg.mouse.get_pos())
        
        start_button.draw(screen)
        end_button.draw(screen)
        
        # 只在有待确认请求时显示确认/拒绝按钮
        if request_pending:
            confirm_button.draw(screen)
            reject_button.draw(screen)
        
        # 显示游戏状态信息
        text = font.render(f"当前回合: {'黑棋' if current_player == 0 else '白棋'}", True, (0,0,0))
        screen.blit(text, (10, 10))
        
        if my_player is not None:
            my_text = font.render(f"你是: {'黑棋' if my_player == 0 else '白棋'}", True, (0,0,0))
            screen.blit(my_text, (10, 30))
        
        # 显示游戏状态
        if game_started:
            status_text = font.render("游戏状态: 进行中", True, (0, 128, 0))
        else:
            status_text = font.render("游戏状态: 未开始", True, (255, 0, 0))
        screen.blit(status_text, (10, 50))
        
        # 显示待确认的请求
        if request_pending:
            request_text = font.render(f"待确认: {request_type}请求来自玩家{'黑棋' if request_from == 0 else '白棋'}", True, (255, 165, 0))
            screen.blit(request_text, (10, 70))

        for event in pg.event.get():
            if event.type == pg.QUIT:
                going = False
            elif event.type == pg.MOUSEBUTTONDOWN:
                pos = pg.mouse.get_pos()
                
                # 处理按钮点击
                if start_button.check_click(pos, event) and not game_started and not request_pending:
                    # 发送开始游戏请求
                    request = {'type': 'request_start'}
                    client_socket.send(json.dumps(request).encode('utf-8'))
                    print("发送开始游戏请求")
                elif end_button.check_click(pos, event) and game_started and not request_pending:
                    # 发送结束游戏请求
                    request = {'type': 'request_end'}
                    client_socket.send(json.dumps(request).encode('utf-8'))
                    print("发送结束游戏请求")
                elif confirm_button.check_click(pos, event) and request_pending:
                    # 确认请求
                    request = {'type': 'confirm_request'}
                    client_socket.send(json.dumps(request).encode('utf-8'))
                    print("确认请求")
                elif reject_button.check_click(pos, event) and request_pending:
                    # 拒绝请求
                    request = {'type': 'reject_request'}
                    client_socket.send(json.dumps(request).encode('utf-8'))
                    print("拒绝请求")
                elif not request_pending and not game_over and game_started and current_player == my_player:
                    # 在棋盘上落子
                    x = (pos[0] - 27) // 40
                    y = (pos[1] - 27) // 40
                    print(f"Clicked at {pos}, grid x={x}, y={y}, my_player={my_player}, current_player={current_player}, game_over={game_over}")
                    if 0 <= x < 15 and 0 <= y < 15:
                        if board[y][x] == ' ':
                            move = {'type': 'move', 'x': x, 'y': y}
                            client_socket.send(json.dumps(move).encode('utf-8'))
                            print(f"Sent move: {move}")
                        else:
                            print("Position not empty")
                    else:
                        print("Out of bounds")

        # 绘制棋子
        for i in range(15):
            for j in range(15):
                if board[i][j] == 'X':
                    screen.blit(black, (27 + j * 40 - 18, 27 + i * 40 - 18))
                elif board[i][j] == 'O':
                    screen.blit(white, (27 + j * 40 - 18, 27 + i * 40 - 18))

        if game_over and game_started:
            win_text = font.render("游戏结束", True, (255,0,0))
            screen.blit(win_text, (WIDTH//2 - 50, HEIGHT//2))

        pg.display.update()
        clock.tick(60)

    client_socket.close()
    pg.quit()

if __name__ == "__main__":
    pg.init()
    main_dir = os.path.split(os.path.abspath(__file__))[0]
    WIDTH, HEIGHT = 800, 615
    font = pg.font.Font('font/12345.TTF', 20)
    main()