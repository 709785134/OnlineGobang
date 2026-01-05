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
lock = threading.Lock()

def check_win(board_inner):
    # 检查行
    for row in board_inner:
        if 'OOOOO' in ''.join(row) or 'XXXXX' in ''.join(row):
            return True
    # 检查列
    for col in range(15):
        column = [board_inner[row][col] for row in range(15)]
        if 'OOOOO' in ''.join(column) or 'XXXXX' in ''.join(column):
            return True
    # 检查对角线 (左上到右下)
    for i in range(11):
        for j in range(11):
            diag = [board_inner[i+k][j+k] for k in range(5)]
            if 'OOOOO' in ''.join(diag) or 'XXXXX' in ''.join(diag):
                return True
    # 检查对角线 (右上到左下)
    for i in range(11):
        for j in range(4, 15):
            diag = [board_inner[i+k][j-k] for k in range(5)]
            if 'OOOOO' in ''.join(diag) or 'XXXXX' in ''.join(diag):
                return True
    return False

def handle_client(client_socket, player_id):
    global current_player, board
    client_socket.send(json.dumps({'type': 'start', 'player': player_id}).encode('utf-8'))
    while True:
        try:
            data = client_socket.recv(1024)
            if not data:
                break
            move = json.loads(data.decode('utf-8'))
            if move['type'] == 'move':
                x, y = move['x'], move['y']
                with lock:
                    if board[y][x] == ' ' and current_player == player_id:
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
                            break
        except:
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