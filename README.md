# Simple Flask API
A simple CRUD Library for managing and collecting book's data. Allowing the user to create, retrive, update, delete data for intended purpose. Using Flask with Python integrated with RESTful API and sqLite3 database for the storing data.
## Changes and Features
* Modified the Retrival, Update of data and added a Delete route in line with RESTful API
* Search character for Author, Title and Published [Year]
* Implemented Swagger documentation
* (partially functioning UI for dynamic testing)
### Swagger documentations:
```http://localhost:5000/apidocs```

### How to use
prefered
* python 3.9

1. Clone this project
2. run ```pip install pipenv```- create the environment folder
3. ```pipenv shell``` - activate the environment, type ```exit``` to exit
4. run ```pipenv install```also ```pip install requirements.txt```
5. run ```python app.py```

### API request examples:
To access the data, just open the browser and access the API as the examples below.

Open Interface:
```http://127.0.0.1:5000/admin```

Get all books:
```http://127.0.0.1:5000/books```

Get books were the author is *Connie Willis*
```http://127.0.0.1:/books/find/?author=Connie+Willis```

Get books published in 2010
```http://127.0.0.1:5000/books/find/?published=2010```

Post:
```http://127.0.0.1:5000/books/add```

Update and Delete:
```http://127.0.0.1:5000/books/<int:id>```
