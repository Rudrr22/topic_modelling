
import json
import re
from html.parser import HTMLParser

class IMDBParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.movies = []
        self.in_movie_item = False
        self.in_title_tag = False
        self.in_year_tag = False
        self.in_rating_tag = False
        self.current_movie = {}
        self.count = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'li' and 'class' in attrs and 'ipc-metadata-list-summary-item' in attrs['class']:
            self.in_movie_item = True
            self.current_movie = {}

        if self.in_movie_item and self.count < 25:
            if tag == 'a' and 'class' in attrs and 'ipc-title-link-wrapper' in attrs['class']:
                href = attrs.get('href', '')
                match = re.search(r'/title/(tt\d+)/', href)
                if match:
                    self.current_movie['id'] = match.group(1)

            if tag == 'h3' and 'class' in attrs and 'ipc-title__text' in attrs['class']:
                self.in_title_tag = True

            if tag == 'span' and 'class' in attrs and 'dli-title-metadata-item' in attrs['class']:
                self.in_year_tag = True

            if tag == 'span' and 'class' in attrs and 'ipc-rating-star--rating' in attrs['class']:
                self.in_rating_tag = True

    def handle_endtag(self, tag):
        if tag == 'li' and self.in_movie_item:
            self.in_movie_item = False
            if self.current_movie and len(self.current_movie) == 4 and self.count < 25:
                self.movies.append(self.current_movie)
                self.count += 1
            self.current_movie = {}

        if tag == 'h3' and self.in_title_tag:
            self.in_title_tag = False

        if tag == 'span' and self.in_year_tag:
            self.in_year_tag = False

        if tag == 'span' and self.in_rating_tag:
            self.in_rating_tag = False

    def handle_data(self, data):
        if self.in_title_tag:
            # The title is prefixed with its rank, like "1. The Shawshank Redemption"
            # We need to remove the rank.
            title = re.sub(r'^\d+\.\s*', '', data.strip())
            if title:
                self.current_movie['title'] = title
                self.in_title_tag = False

        if self.in_year_tag:
            year_match = re.search(r'\d{4}', data)
            if year_match:
                self.current_movie['year'] = year_match.group(0)
                self.in_year_tag = False


        if self.in_rating_tag and 'rating' not in self.current_movie:
            if data.strip():
                self.current_movie['rating'] = data.strip()
                self.in_rating_tag = False


with open('imdb.html', 'r', encoding='utf-8') as f:
    html = f.read()

parser = IMDBParser()
parser.feed(html)

with open('movies.json', 'w') as f:
    json.dump(parser.movies, f, indent=2)
