import { apiClient } from './client';

export interface Token {
  access_token: string;
  token_type: string;
}

export interface User {
  id: string;
  username: string;
  created_at: string;
}

export const authApi = {
  login: async (username: string, password: string):Promise<Token> => {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    const response = await apiClient.post<Token>('/auth/login', formData, {
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
    });
    return response.data;
  },

  signup: async (username: string, password: string):Promise<User> => {
    const response = await apiClient.post<User>('/auth/signup', { username, password });
    return response.data;
  },

  changePassword: async (old_password: string, new_password: string):Promise<{message: string}> => {
    const response = await apiClient.post<{message: string}>('/auth/change-password', { old_password, new_password });
    return response.data;
  },
};
