from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe

from .forms import CommentForm, PostForm, UserForm
from .models import Category, Comment, Post

POSTS_PER_PAGE = 10
User = get_user_model()


def public_posts():
    return (Q(category__isnull=True) | Q(category__is_published=True)) & Q(
        is_published=True,
        pub_date__lte=timezone.now(),
    )


def posts_with_related_objects():
    return Post.objects.select_related('author', 'category', 'location')


def paginate_posts(request, posts):
    posts = posts.annotate(comment_count=Count('comments')).order_by(
        '-pub_date', '-pk'
    )
    return Paginator(posts, POSTS_PER_PAGE).get_page(request.GET.get('page'))


def get_visible_post(user, post_id):
    visibility = public_posts()
    if user.is_authenticated:
        visibility |= Q(author=user)
    return get_object_or_404(
        posts_with_related_objects().filter(visibility), pk=post_id
    )


def render_post_detail(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author'),
    })


@require_safe
def index(request):
    posts = posts_with_related_objects().filter(public_posts())
    return render(request, 'blog/index.html', {
        'page_obj': paginate_posts(request, posts),
    })


@require_safe
def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    posts = posts_with_related_objects().filter(
        public_posts(), category=category
    )
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': paginate_posts(request, posts),
    })


@require_safe
def profile(request, username):
    owner = get_object_or_404(User, username=username)
    posts = posts_with_related_objects().filter(author=owner)
    if request.user != owner:
        posts = posts.filter(public_posts())
    return render(request, 'blog/profile.html', {
        'profile': owner,
        'page_obj': paginate_posts(request, posts),
    })


@login_required
def edit_profile(request):
    data = request.POST if request.method == 'POST' else None
    form = UserForm(data, instance=request.user)
    if form.is_valid():
        user = form.save()
        return redirect('blog:profile', username=user.username)
    return render(request, 'blog/user.html', {'form': form})


@require_safe
def post_detail(request, post_id):
    post = get_visible_post(request.user, post_id)
    return render_post_detail(request, post, CommentForm())


@login_required
def create_post(request):
    data = request.POST if request.method == 'POST' else None
    form = PostForm(data, files=request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    data = request.POST if request.method == 'POST' else None
    form = PostForm(data, files=request.FILES or None, instance=post)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    form = PostForm(instance=post)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_POST
def add_comment(request, post_id):
    post = get_visible_post(request.user, post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render_post_detail(request, post, form)


@login_required
def edit_comment(request, post_id, comment_id):
    post = get_visible_post(request.user, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    data = request.POST if request.method == 'POST' else None
    form = CommentForm(data, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': form,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    post = get_visible_post(request.user, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/comment.html', {'comment': comment})
