CC = gcc
CFLAGS = -Wall -Wextra -O2
TARGET = a.exe
SRC = bubble.c

all: $(TARGET)

$(TARGET): $(SRC)
	$(CC) $(CFLAGS) -o $(TARGET) $(SRC)

clean:
	rm -f $(TARGET)