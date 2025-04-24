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
});