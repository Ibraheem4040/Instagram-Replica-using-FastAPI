// Load timeline posts when the page loads
document.addEventListener('DOMContentLoaded', function() {
    loadTimelinePosts();
});

async function loadTimelinePosts() {
    const postsContainer = document.getElementById('timeline-posts');
    if (!postsContainer) return;

    try {
        const response = await fetch('/get_timeline_posts');
        const posts = await response.json();

        if (posts.length === 0) {
            postsContainer.innerHTML = `
                <div class="empty-posts">
                    <p>No posts to show. Follow some users to see their posts here!</p>
                </div>
            `;
            return;
        }

        postsContainer.innerHTML = posts.map(post => `
            <div class="post-card">
                <div class="post-header">
                    <a href="/profile/${post.user_id}" class="post-author">
                        <i class="fas fa-user-circle"></i>
                        <span>${post.author_profile_name}</span>
                    </a>
                </div>
                <img src="${post.image_url}" alt="Post image" class="post-image">
                <div class="post-caption">
                    <p><strong>${post.author_profile_name}</strong> ${post.caption}</p>
                </div>
                <div class="post-meta">
                    <span>${new Date(post.Date).toLocaleDateString()}</span>
                </div>
                <div class="post-comments">
                    <h4>Comments</h4>
                    <ul>
                        ${(post.comments || []).slice().sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp)).map(comment => `
                            <li><strong>@${comment.username}:</strong> ${comment.text}</li>
                        `).join('')}
                    </ul>
                    <form action="/add_comment/${post.id}" method="POST" class="comment-form">
                        <input type="text" name="comment" maxlength="200" placeholder="Add a comment..." required style="width:70%;padding:4px;">
                        <button type="submit" class="primary-btn" style="padding:4px 8px;">Comment</button>
                    </form>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading timeline posts:', error);
        postsContainer.innerHTML = '<div class="empty-posts"><p>Error loading posts</p></div>';
    }
} 