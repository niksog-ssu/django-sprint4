import pytest
from django.urls import reverse
from django.utils import timezone

from blog.forms import PostForm
from blog.models import Category, Comment, Post


@pytest.mark.django_db
def test_deleting_category_keeps_post_visible(client, django_user_model):
    user = django_user_model.objects.create_user(username='author')
    category = Category.objects.create(title='Category', slug='category')
    post = Post.objects.create(
        author=user, title='Post', text='Text', pub_date=timezone.now(),
        category=category,
    )
    category.delete()
    post.refresh_from_db()
    assert post.category is None
    assert client.get(reverse('blog:post_detail', args=[post.pk])).status_code == 200
    assert client.get(reverse('blog:index')).status_code == 200
    assert b'Post' in client.get(reverse('blog:index')).content


def test_edit_form_and_comment_fields():
    assert 'is_published' in PostForm.base_fields
    assert Comment._meta.get_field('created_at')
    assert not any(field.name == 'is_published' for field in Comment._meta.fields)
