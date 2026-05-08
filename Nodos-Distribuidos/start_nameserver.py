# start_nameserver.py
import Pyro5.nameserver

if __name__ == "__main__":
    Pyro5.nameserver.start_ns(host="0.0.0.0", port=9090)
    print("Pyro5 Name Server started on port 9090")