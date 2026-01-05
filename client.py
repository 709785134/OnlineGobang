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
lock = threading.Lock()

def receive_updates(client_socket):
    global board, current_player, my_player, game_over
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
                            print("游戏结束")
        except Exception as e:
            print(f"Receive error: {e}")
            break

def main():
    global my_player, current_player, game_over
    pg.init()
    clock = pg.time.Clock()
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    black = pg.image.load("data/chess_black.png").convert_alpha()
    white = pg.image.load("data/chess_white.png").convert_alpha()
    background = pg.image.load("data/bg.png").convert_alpha()
    pg.display.set_caption("网络五子棋")

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((HOST, PORT))

    threading.Thread(target=receive_updates, args=(client_socket,)).start()

    going = True
    while going:
        screen.blit(background, (0, 0))
        text = font.render(f"当前回合: {'黑棋' if current_player == 0 else '白棋'}", True, (0,0,0))
        screen.blit(text, (10, 10))
        if my_player is not None:
            my_text = font.render(f"你是: {'黑棋' if my_player == 0 else '白棋'}", True, (0,0,0))
            screen.blit(my_text, (10, 30))

        for event in pg.event.get():
            if event.type == pg.QUIT:
                going = False
            elif event.type == pg.MOUSEBUTTONDOWN and not game_over and current_player == my_player:
                pos = pg.mouse.get_pos()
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

        if game_over:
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