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
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading timeline posts:', error);
        postsContainer.innerHTML = '<div class="empty-posts"><p>Error loading posts</p></div>';
    }
} 