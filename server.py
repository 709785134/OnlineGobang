import socket
import threading
import json

# 服务器配置
HOST = '0.0.0.0'
PORT = 9999

# 游戏状态
board = [[' '] * 15 for _ in range(15)]
players = []  # 存储两个客户端的socket
current_player = 0  # 0 for black, 1 for white
game_started = False  # 游戏是否开始
game_request = None  # 存储游戏请求类型（'start', 'end'）和发起方
game_request_data = None  # 存储请求相关数据
lock = threading.Lock()

def check_win(board_inner):
    # 检查行
    for row in range(15):
        for col in range(11):  # 只需要检查到第11列，因为连续5个棋子最多从第11列开始
            if (board_inner[row][col] != ' ' and 
                board_inner[row][col] == board_inner[row][col+1] == 
                board_inner[row][col+2] == board_inner[row][col+3] == 
                board_inner[row][col+4]):
                return True
    
    # 检查列
    for col in range(15):
        for row in range(11):  # 只需要检查到第11行
            if (board_inner[row][col] != ' ' and 
                board_inner[row][col] == board_inner[row+1][col] == 
                board_inner[row+2][col] == board_inner[row+3][col] == 
                board_inner[row+4][col]):
                return True
    
    # 检查对角线 (左上到右下)
    for row in range(11):
        for col in range(11):
            if (board_inner[row][col] != ' ' and 
                board_inner[row][col] == board_inner[row+1][col+1] == 
                board_inner[row+2][col+2] == board_inner[row+3][col+3] == 
                board_inner[row+4][col+4]):
                return True
    
    # 检查对角线 (右上到左下)
    for row in range(11):
        for col in range(4, 15):
            if (board_inner[row][col] != ' ' and 
                board_inner[row][col] == board_inner[row+1][col-1] == 
                board_inner[row+2][col-2] == board_inner[row+3][col-3] == 
                board_inner[row+4][col-4]):
                return True
                
    return False

def handle_client(client_socket, player_id):
    global current_player, board, game_started, game_request, game_request_data
    client_socket.send(json.dumps({'type': 'start', 'player': player_id}).encode('utf-8'))
    while True:
        try:
            data = client_socket.recv(1024)
            if not data:
                break
            message = json.loads(data.decode('utf-8'))
            
            if message['type'] == 'move':
                x, y = message['x'], message['y']
                with lock:
                    if board[y][x] == ' ' and current_player == player_id and game_started:
                        print(f"Player {player_id} moved to {x},{y}")
                        board[y][x] = 'X' if player_id == 0 else 'O'
                        current_player = 1 - current_player
                        win = check_win(board)
                        update = {'type': 'update', 'board': board, 'current_player': current_player, 'win': win}
                        update_str = json.dumps(update) + '\n'
                        for p in players:
                            try:
                                p.send(update_str.encode('utf-8'))
                                print("Sent update")
                            except Exception as e:
                                print(f"Send error: {e}")
                        if win:
                            game_started = False
                            break
            elif message['type'] == 'request_start':
                with lock:
                    if not game_started:
                        game_request = 'start'
                        game_request_data = {'from': player_id}
                        # 通知两个玩家有开始游戏请求
                        request_msg = {'type': 'game_request', 'request_type': 'start', 'from': player_id}
                        for p in players:
                            try:
                                p.send(json.dumps(request_msg).encode('utf-8') + b'\n')
                            except Exception as e:
                                print(f"Send error: {e}")
            elif message['type'] == 'request_end':
                with lock:
                    if game_started:
                        game_request = 'end'
                        game_request_data = {'from': player_id}
                        # 通知两个玩家有结束游戏请求
                        request_msg = {'type': 'game_request', 'request_type': 'end', 'from': player_id}
                        for p in players:
                            try:
                                p.send(json.dumps(request_msg).encode('utf-8') + b'\n')
                            except Exception as e:
                                print(f"Send error: {e}")
            elif message['type'] == 'confirm_request':
                with lock:
                    if game_request and game_request_data['from'] != player_id:
                        # 对方确认了请求
                        confirm_type = game_request
                        if confirm_type == 'start':
                            # 开始游戏
                            board = [[' '] * 15 for _ in range(15)]
                            current_player = 0
                            game_started = True
                            game_request = None
                            game_request_data = None
                            # 通知两个玩家游戏开始
                            start_msg = {'type': 'game_start'}
                            for p in players:
                                try:
                                    p.send(json.dumps(start_msg).encode('utf-8') + b'\n')
                                except Exception as e:
                                    print(f"Send error: {e}")
                        elif confirm_type == 'end':
                            # 结束游戏
                            board = [[' '] * 15 for _ in range(15)]
                            current_player = 0
                            game_started = False
                            game_request = None
                            game_request_data = None
                            # 通知两个玩家游戏结束
                            end_msg = {'type': 'game_end'}
                            for p in players:
                                try:
                                    p.send(json.dumps(end_msg).encode('utf-8') + b'\n')
                                except Exception as e:
                                    print(f"Send error: {e}")
            elif message['type'] == 'reject_request':
                with lock:
                    if game_request:
                        game_request = None
                        game_request_data = None
                        # 通知两个玩家请求被拒绝
                        reject_msg = {'type': 'request_rejected'}
                        for p in players:
                            try:
                                p.send(json.dumps(reject_msg).encode('utf-8') + b'\n')
                            except Exception as e:
                                print(f"Send error: {e}")
        except Exception as e:
            print(f"Error handling client: {e}")
            break
    client_socket.close()

def main():
    hostname = socket.gethostname()
    IPAddr = socket.gethostbyname(hostname)
    print(f"本机IP: {IPAddr}, 启动服务器...")
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(2)
    print("服务器启动，等待玩家连接...")

    while len(players) < 2:
        client, addr = server.accept()
        players.append(client)
        print(f"玩家 {len(players)} 连接: {addr}")
        threading.Thread(target=handle_client, args=(client, len(players)-1)).start()

    print("游戏开始！")

if __name__ == "__main__":
    main()