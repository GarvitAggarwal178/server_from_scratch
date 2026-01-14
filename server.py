import socket
from urllib.parse import unquote_plus

def parse_http(sock):
    request_data = b''
    while b'\r\n\r\n' not in request_data:
        data = sock.recv(1024)
        if not data:
            raise ConnectionError("Connection closed")
        request_data += data
    
    header,body = request_data.split(b'\r\n\r\n',1)
    header_lines = header.decode('utf-8').split('\r\n')
    request_line = header_lines[0]
    method, path, version = request_line.split(' ')

    if '?' in path:
        path, query = path.split('?',1)
        query = parse_query(query)
    else:
        path = path
        query = {}

    headers = {}
    for line in header_lines[1:]:
        key, value = line.split(':',1)
        headers[key.strip().lower()] = value
    
    if 'content-length' in headers:
        length = int(headers['content-length'])
        
        while len(body) < length:
            data = sock.recv(length - len(body))
            if not data:
                raise ConnectionError("Connection closed")
            body += data
    
    form_data={}
    if method == 'POST' and 'content-type' in headers:
        if 'application/x-www-form-urlencoded' in headers['content-type']:
            form_data = parse_query(body.decode('utf-8'))
    return method, path, version, headers, body, query, form_data

def build_http_response(status_code, reason_phrase, headers, body):
    response_line = f"HTTP/1.1 {status_code} {reason_phrase}\r\n"
    header_lines = ''
    for key, value in headers.items():
        header_lines += f"{key.title()}: {value}\r\n"
    blank_line = "\r\n"
    return (response_line + header_lines + blank_line).encode('utf-8') + body


def handle_client(client_sock):
    """
    Handle one HTTP request/response cycle. 
    """
    try:
        method, path, version, headers, body, query, form_data = parse_http(client_sock)
        print(f"{method} {path}")
        

        if path == '/': 
            response_body = b'<h1>Welcome to My Server!</h1>'
            response_headers = {
                'content-type': 'text/html',
                'content-length': str(len(response_body))
            }
            response = build_http_response(200, 'OK', response_headers, response_body)
        elif path == '/search':
            term = query.get('q','')
            page = query.get('page','1')
            response_body = f"<h1>Search Results for '{term}' - Page {page}</h1>".encode('utf-8')
            response_headers = {
                'content-type': 'text/html',
                'content-length': str(len(response_body))
            }
            response = build_http_response(200, 'OK', response_headers, response_body)
        elif path == '/hello':
            response_body = b'Hello, World!'
            response_headers = {
                'content-type': 'text/plain',
                'content-length': str(len(response_body))
            }
            response = build_http_response(200, 'OK', response_headers, response_body)
        
        elif path == '/login' and method == 'GET':
            # Serve the login form
            response_body = b'''
            <html>
            <body>
                <h1>Login</h1>
                <form method="POST" action="/login">
                    <input type="text" name="username" placeholder="Username"><br>
                    <input type="password" name="password" placeholder="Password"><br>
                    <button type="submit">Login</button>
                </form>
            </body>
            </html>
            '''
            response_headers = {
                'content-type': 'text/html',
                'content-length':  str(len(response_body))
            }
            response = build_http_response(200, 'OK', response_headers, response_body)
        
        elif path == '/login' and method == 'POST': 
            username = form_data.get('username', 'unknown')
            password = form_data.get('password', 'unknown')
            
            response_body = f'''
            <html>
            <body>
                <h1>Login Received</h1>
                <p>Username: {username}</p>
                <p>Password: {password}</p>
            </body>
            </html>
            '''
            
            response_headers = {
                'content-type': 'text/html',
                'content-length': str(len(response_body))
            }
            response = build_http_response(200, 'OK', response_headers, response_body)
        

        else:
            response_body = b'<h1>404 Not Found</h1>'
            response_headers = {
                'content-type': 'text/html',
                'content-length': str(len(response_body))
            }
            response = build_http_response(404, 'Not Found', response_headers, response_body)
        

        client_sock.sendall(response)
    except ConnectionError:
        print("Connection closed by client")
    except ValueError as e:
        print(f"Malformed request: {str(e)}")
        error_body = b'<h1>400 Bad Request</h1>'
        error_headers = {
            'content-type': 'text/html',
            'content-length': str(len(error_body))
        }
        error_response = build_http_response(400, 'Bad Request', error_headers, error_body)
        client_sock.sendall(error_response)
    except Exception as e:
        print(f"Error: {str(e)}")
    finally:
        client_sock.close()


def parse_query(query):
    if not query:
        return {}
    params = {}
    for pair in query.split('&'):
        if '=' in pair:
            key, value = pair.split('=',1)
            params[unquote_plus(key)] = unquote_plus(value)
        else:
            params[unquote_plus(pair)] = ''
    return params


def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.bind(('localhost', 8080))
    server_socket.listen(5)

    while True:
        client_socket, address = server_socket.accept()
        print(f"Connection from {address}")
        handle_client(client_socket)

if __name__ == '__main__':
    main()