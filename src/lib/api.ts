import { CreateNoteRequest, Note, NotesListResponse, PresignRequest, PresignResponse, SearchParams } from '@/types/note';
import axios, { AxiosInstance, AxiosResponse } from 'axios';
import { authService } from './auth';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    const baseURL =
      import.meta.env.VITE_API_BASE_URL ||
      "https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/Prod";
    console.log(
      "🔵 Environment VITE_API_BASE_URL:",
      import.meta.env.VITE_API_BASE_URL
    );
    console.log("🔵 Using API Base URL:", baseURL);

    this.client = axios.create({
      baseURL,
      headers: {
        "Content-Type": "application/json",
      },
      timeout: 30000, // 30 second timeout for AWS Lambda
    });

    // Add auth interceptor (optional for AWS backend)
    this.client.interceptors.request.use((config) => {
      const token = authService.getToken();
      if (token && token !== 'mock_token') {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Add response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          authService.removeToken();
          window.location.href = '/login';
        }
        // Handle AWS API Gateway errors
        if (error.response?.status === 403) {
          console.warn('API access denied - check CORS and authentication');
        }
        return Promise.reject(error);
      }
    );
  }

  // Notes endpoints
  async createNote(data: CreateNoteRequest): Promise<Note> {
    console.log("🔵 Creating note with data:", data);
    console.log("🔵 API URL:", this.client.defaults.baseURL + "/api/notes");

    try {
      const response: AxiosResponse<Note> = await this.client.post(
        "/api/notes",
        data
      );
      console.log("✅ Create note response:", response.data);
      return response.data;
    } catch (error: unknown) {
      console.error("❌ Create note error:", error);
      if (error && typeof error === "object" && "response" in error) {
        const axiosError = error as {
          response?: { data?: unknown; status?: number };
        };
        console.error("❌ Error response:", axiosError.response?.data);
        console.error("❌ Error status:", axiosError.response?.status);
      }
      throw error;
    }
  }

  async getNotes(params?: SearchParams): Promise<NotesListResponse> {
    console.log('Getting notes with params:', params);
    console.log('API URL:', this.client.defaults.baseURL + '/api/notes');
    const response: AxiosResponse<NotesListResponse> = await this.client.get('/api/notes', { params });
    console.log('Get notes response:', response.data);
    return response.data;
  }

  async getNoteById(id: string): Promise<Note> {
    const response: AxiosResponse<Note> = await this.client.get(`/api/notes/${id}`);
    return response.data;
  }

  async deleteNote(id: string): Promise<void> {
    await this.client.delete(`/api/notes/${id}`);
  }

  async updateNote(id: string, data: Partial<CreateNoteRequest>): Promise<Note> {
    const response: AxiosResponse<Note> = await this.client.patch(`/api/notes/${id}`, data);
    return response.data;
  }

  // Presigned URL for file upload
  async getPresignedUrl(noteId: string, data: PresignRequest): Promise<PresignResponse> {
    const response: AxiosResponse<PresignResponse> = await this.client.post(`/api/notes/${noteId}/presign`, data);
    return response.data;
  }

  // Upload file using presigned URL
  async uploadFile(uploadUrl: string, file: File, onProgress?: (progress: number) => void): Promise<void> {
    await axios.put(uploadUrl, file, {
      headers: {
        'Content-Type': file.type,
      },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(progress);
        }
      },
    });
  }
}

export const apiClient = new ApiClient();
