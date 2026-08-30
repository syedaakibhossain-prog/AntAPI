import socket


server = socket.socket(
    socket.AF_INET,
    socket.SOCK_STREAM
)

server.bind(("localhost", 8000))
server.listen(5)

print("waiting for connection...")

client, address = server.accept()

print("connected : " , address)
data1 = client.recv(5)
data2 = client.recv(5)
data3 = client.recv(5)

print("data 1:", data1)
print("data 2:", data2)
print("data 3:", data3)

client.close()
server.close()