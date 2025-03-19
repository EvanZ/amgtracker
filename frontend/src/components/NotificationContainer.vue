<template>
  <div class="notification-container">
    <TransitionGroup name="notification">
      <div 
        v-for="notification in validNotifications" 
        :key="notification.id"
        class="notification"
        :class="notificationClasses(notification)"
      >
        <div class="notification-icon">
          <i :class="getIconClass(notification.type)"></i>
        </div>
        <div class="notification-content">
          <div class="notification-title">{{ notification.title }}</div>
          <div class="notification-message">{{ notification.message }}</div>
        </div>
        <button 
          v-if="notification.dismissible" 
          class="notification-close"
          @click="dismissNotification(notification.id)"
          aria-label="Close notification"
        >
          <i class="fas fa-times"></i>
        </button>
      </div>
    </TransitionGroup>
    
    <!-- Clear all notifications button (only shown when there are notifications) -->
    <div v-if="validNotifications.length > 0" class="clear-all-container">
      <button @click="clearAllNotifications" class="clear-all-button">
        <i class="fas fa-trash"></i> Clear All
      </button>
    </div>
  </div>
</template>

<script>
import { notificationService } from '../services/notification'
import { computed } from 'vue'

export default {
  name: 'NotificationContainer',
  setup() {
    // Only show notifications that have valid messages
    const validNotifications = computed(() => {
      return notificationService.notifications.value.filter(notification => 
        notification && 
        notification.message && 
        typeof notification.message === 'string' && 
        notification.message.trim() !== ''
      )
    })
    
    const getIconClass = (type) => {
      switch (type) {
        case 'success': return 'fas fa-check-circle'
        case 'error': return 'fas fa-exclamation-circle'
        case 'warning': return 'fas fa-exclamation-triangle'
        case 'info': return 'fas fa-info-circle'
        default: return 'fas fa-bell'
      }
    }
    
    const notificationClasses = (notification) => {
      return {
        [`notification-${notification.type}`]: true
      }
    }
    
    const dismissNotification = (id) => {
      notificationService.remove(id)
    }
    
    const clearAllNotifications = () => {
      notificationService.clearAll()
    }

    return {
      notificationService,
      validNotifications,
      getIconClass,
      notificationClasses,
      dismissNotification,
      clearAllNotifications
    }
  }
}
</script>

<style scoped>
.notification-container {
  position: fixed;
  top: 20px;
  right: 20px;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 400px;
  width: calc(100% - 40px);
}

.notification {
  display: flex;
  align-items: flex-start;
  background-color: var(--secondary-color);
  border-radius: 6px;
  padding: 15px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  border-left: 4px solid gray;
}

.notification-success {
  border-left-color: #00c853;
}

.notification-error {
  border-left-color: var(--accent-color);
}

.notification-warning {
  border-left-color: #f9a825;
}

.notification-info {
  border-left-color: #2196f3;
}

.notification-icon {
  margin-right: 12px;
  font-size: 1.2rem;
  padding-top: 2px;
}

.notification-success .notification-icon {
  color: #00c853;
}

.notification-error .notification-icon {
  color: var(--accent-color);
}

.notification-warning .notification-icon {
  color: #f9a825;
}

.notification-info .notification-icon {
  color: #2196f3;
}

.notification-content {
  flex: 1;
}

.notification-title {
  font-weight: bold;
  margin-bottom: 5px;
  font-size: 1rem;
}

.notification-message {
  font-size: 0.9rem;
  color: var(--light-text);
}

.notification-close {
  background: none;
  border: none;
  color: #999;
  cursor: pointer;
  font-size: 0.9rem;
  transition: color 0.2s;
  padding: 0;
  margin-left: 10px;
}

.notification-close:hover {
  color: white;
}

.clear-all-container {
  margin-top: 10px;
  text-align: right;
}

.clear-all-button {
  background-color: rgba(50, 50, 50, 0.8);
  color: white;
  border: none;
  border-radius: 4px;
  padding: 8px 12px;
  font-size: 0.8rem;
  cursor: pointer;
  transition: background-color 0.2s;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.clear-all-button:hover {
  background-color: rgba(70, 70, 70, 0.9);
}

/* Transition animations */
.notification-enter-active,
.notification-leave-active {
  transition: all 0.3s ease;
}

.notification-enter-from {
  opacity: 0;
  transform: translateX(30px);
}

.notification-leave-to {
  opacity: 0;
  transform: translateX(30px);
}
</style> 