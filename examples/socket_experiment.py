import socket


server = socket.socket(
    socket.AF_INET,
    socket.SOCK_STREAM
)

server.bind(("localhost", 8000))

server.listen(5)

print("server listening on:", server.getsockname())

client, address = server.accept()

print("client:", client)
print("client address:", address)

data = client.recv(4096)
print(data.decode("utf-8"))