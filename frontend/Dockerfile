FROM nginxinc/nginx-unprivileged:alpine

COPY frontend/index.html /usr/share/nginx/html/index.html

COPY frontend/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]