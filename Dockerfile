# Stadio 1: Jekyll costruisce il sito. Stadio 2: nginx serve solo i file statici.
FROM ruby:4.0-alpine AS build
# tzdata: senza, Jekyll ignora timezone Europe/Rome e gli articoli scritti fra mezzanotte e le 2 finiscono al giorno prima
RUN apk add --no-cache build-base git tzdata
WORKDIR /site
COPY Gemfile Gemfile.lock ./
RUN bundle config set --local without 'development' && bundle install
COPY . .
RUN JEKYLL_ENV=production bundle exec jekyll build -d /out

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /out /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO /dev/null http://127.0.0.1/ || exit 1
