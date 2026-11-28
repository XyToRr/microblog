from datetime import datetime, timezone, timedelta
import sqlalchemy as sa
from app import app, db
from app.models import User, Post


def get_or_create_user(username, email, password):
    user = db.session.scalar(sa.select(User).where(User.username == username))
    if user is None:
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
    return user


with app.app_context():
    ronaldo = get_or_create_user('Cristiano Ronaldo', 'crish@mail.com', '123456789')
    speed = get_or_create_user('IShowSpeed', 'speed@mail.com', 'speed12345')

    bodies = ['musordrop', 'qxjzvkrwmbtplfhgdnaeyusoic']
    posts = db.session.scalars(
        speed.posts.select().order_by(Post.timestamp.asc())).all()
    if len(posts) < 2:
        now = datetime.now(timezone.utc)
        posts = [Post(body=bodies[0], author=speed, timestamp=now - timedelta(minutes=30)),
                 Post(body=bodies[1], author=speed, timestamp=now - timedelta(minutes=5))]
        db.session.add_all(posts)
    else:
        posts[0].body, posts[1].body = bodies
    db.session.commit()

    musordrop = posts[0]
    for post in posts[1:]:
        ronaldo.unlike(post)
    ronaldo.follow(speed)
    ronaldo.like(musordrop)
    db.session.commit()

    for u in (ronaldo, speed):
        print(f'{u.username} <{u.email}>: posts={len(db.session.scalars(u.posts.select()).all())}, '
              f'following={u.following_count()}, followers={u.followers_count()}, '
              f'likes received={u.likes_received_count()}')
    print('Ronaldo liked:', [p.body for p in db.session.scalars(ronaldo.liked_posts_query())])
