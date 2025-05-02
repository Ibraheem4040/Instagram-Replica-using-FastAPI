// Handle follow/unfollow button clicks
document.addEventListener('DOMContentLoaded', function() {
    const followBtn = document.getElementById('follow-btn');
    
    if (followBtn) {
        followBtn.addEventListener('click', async function() {
            const userId = this.dataset.userId;
            try {
                const response = await fetch(`/follow/${userId}`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    }
                });
                
                const result = await response.json();
                
                if (result.status === 'success') {
                    // Toggle button appearance
                    if (result.action === 'follow') {
                        this.innerHTML = '<i class="fas fa-user-minus"></i> Unfollow';
                        this.classList.remove('primary-btn');
                        this.classList.add('secondary-btn');
                    } else {
                        this.innerHTML = '<i class="fas fa-user-plus"></i> Follow';
                        this.classList.remove('secondary-btn');
                        this.classList.add('primary-btn');
                    }
                }
            } catch (error) {
                console.error('Error:', error);
            }
        });
    }

    // Handle post creation form
    const postForm = document.getElementById('post-form');
    if (postForm) {
        postForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            
            try {
                const response = await fetch('/create_post', {
                    method: 'POST',
                    body: formData
                });
                
                const result = await response.json();
                
                if (result.status === 'success') {
                    // Clear form
                    this.reset();
                    // Reload posts
                    loadPosts();
                } else {
                    alert(result.message || 'Error creating post');
                }
            } catch (error) {
                console.error('Error:', error);
                alert('Error creating post');
            }
        });
    }

    // Load posts
    loadPosts();
});

async function loadPosts() {
    const postsContainer = document.getElementById('posts-container');
    if (!postsContainer) return;

    // Get the user ID from the URL
    const pathParts = window.location.pathname.split('/');
    const userId = pathParts[pathParts.length - 1];

    try {
        const response = await fetch(`/get_user_posts/${userId}`);
        const result = await response.json();

        if (result.status === 'error') {
            postsContainer.innerHTML = `<div class="empty-posts"><p>${result.message}</p></div>`;
            return;
        }

        const posts = result;
        if (posts.length === 0) {
            postsContainer.innerHTML = '<div class="empty-posts"><p>No posts yet</p></div>';
            return;
        }

        postsContainer.innerHTML = posts.map(post => `
            <div class="post-card">
                <img src="${post.image_url}" alt="Post image" class="post-image">
                <div class="post-caption">
                    <p>${post.caption}</p>
                </div>
                <div class="post-meta">
                    <span>${new Date(post.Date).toLocaleDateString()}</span>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading posts:', error);
        postsContainer.innerHTML = '<div class="empty-posts"><p>Error loading posts</p></div>';
    }
}