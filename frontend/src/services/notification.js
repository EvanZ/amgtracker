/**
 * Simplified notification service for displaying messages to users
 */
import { ref } from 'vue'
import { v4 as uuidv4 } from 'uuid'

// State for notifications - explicitly initialize as empty array
const notifications = ref([])
const defaultDuration = 5000 // 5 seconds
const maxNotifications = 5 // Maximum number of notifications to show at once

/**
 * Add a new notification
 * @param {Object} notification - Notification object with type, message, etc.
 * @returns {String} ID of the notification
 */
const add = (notification) => {
  console.log('Attempting to add notification:', notification)
  
  // Strict validation
  if (!notification) {
    console.warn('Attempted to add null notification - ignoring')
    return null
  }
  
  if (typeof notification !== 'object') {
    console.warn('Attempted to add non-object notification - ignoring')
    return null
  }
  
  if (!notification.message) {
    console.warn('Attempted to add notification without message - ignoring')
    return null
  }
  
  if (typeof notification.message !== 'string') {
    console.warn('Attempted to add notification with non-string message - ignoring')
    return null
  }
  
  if (notification.message.trim() === '') {
    console.warn('Attempted to add notification with empty message - ignoring')
    return null
  }
  
  // Generate unique ID for the notification
  const id = notification.id || uuidv4()
  
  // Create new notification with defaults
  const newNotification = {
    id,
    type: notification.type || 'info',
    message: notification.message.trim(),
    title: notification.title && typeof notification.title === 'string' 
      ? notification.title.trim() 
      : getDefaultTitle(notification.type || 'info'),
    duration: Math.max(1000, notification.duration || defaultDuration),
    timestamp: notification.timestamp || Date.now(),
    dismissible: notification.dismissible !== undefined ? notification.dismissible : true,
    data: notification.data || null
  }
  
  console.log('Adding validated notification:', newNotification)
  
  // Limit the number of notifications
  if (notifications.value.length >= maxNotifications) {
    // Remove the oldest notification
    const oldestNotification = notifications.value[0]
    remove(oldestNotification.id)
  }
  
  // Add to list
  notifications.value.push(newNotification)
  
  // Auto-dismiss if duration is set
  if (newNotification.duration > 0) {
    setTimeout(() => {
      remove(id)
    }, newNotification.duration)
  }
  
  return id
}

/**
 * Remove a notification by ID
 * @param {String} id - ID of the notification to remove
 */
const remove = (id) => {
  if (!id) return false
  
  const index = notifications.value.findIndex(n => n.id === id)
  if (index !== -1) {
    notifications.value.splice(index, 1)
    return true
  }
  return false
}

/**
 * Clear all notifications
 */
const clearAll = () => {
  notifications.value = []
}

/**
 * Get default title based on notification type
 */
const getDefaultTitle = (type) => {
  switch (type) {
    case 'success': return 'Success'
    case 'error': return 'Error'
    case 'warning': return 'Warning'
    case 'info': return 'Information'
    default: return 'Notification'
  }
}

/**
 * Helper methods for common notification types
 */
const info = (message, options = {}) => {
  return add({ type: 'info', message, ...options })
}

const success = (message, options = {}) => {
  return add({ type: 'success', message, ...options })
}

const warning = (message, options = {}) => {
  return add({ type: 'warning', message, ...options })
}

const error = (message, options = {}) => {
  return add({ type: 'error', message, ...options })
}

export const notificationService = {
  notifications,
  add,
  remove,
  clearAll,
  info,
  success,
  warning,
  error
} 