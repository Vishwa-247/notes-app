import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { apiClient } from '@/lib/api';
import { CheckCircle, Loader2, XCircle } from 'lucide-react';
import { useState } from 'react';

export const ApiTest = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [responseData, setResponseData] = useState<any>(null);
  const [errorMessage, setErrorMessage] = useState<string>('');

  const testConnection = async () => {
    setIsLoading(true);
    setConnectionStatus('idle');
    setResponseData(null);
    setErrorMessage('');

    try {
      console.log('Testing API connection to:', import.meta.env.VITE_API_BASE_URL || 'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/dev');
      console.log('Full URL:', (import.meta.env.VITE_API_BASE_URL || 'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/dev') + '/api/notes');
      
      const response = await apiClient.getNotes();
      console.log('API Response:', response);
      
      setConnectionStatus('success');
      setResponseData(response);
    } catch (error: any) {
      console.error('API Error:', error);
      setConnectionStatus('error');
      setErrorMessage(error.response?.data?.message || error.message || 'Unknown error');
    } finally {
      setIsLoading(false);
    }
  };

  const createTestNote = async () => {
    setIsLoading(true);
    try {
      const newNote = await apiClient.createNote({
        title: 'Test Note from Frontend',
        body: 'This note was created by the React frontend connecting to AWS Lambda backend!'
      });
      console.log('Created note:', newNote);
      
      // Refresh the notes list
      await testConnection();
    } catch (error: any) {
      console.error('Create note error:', error);
      setErrorMessage(error.response?.data?.message || error.message || 'Failed to create note');
    } finally {
      setIsLoading(false);
    }
  };

  const getStatusIcon = () => {
    switch (connectionStatus) {
      case 'success':
        return <CheckCircle className="h-5 w-5 text-green-500" />;
      case 'error':
        return <XCircle className="h-5 w-5 text-red-500" />;
      default:
        return null;
    }
  };

  const getStatusBadge = () => {
    switch (connectionStatus) {
      case 'success':
        return <Badge variant="default" className="bg-green-100 text-green-800">Connected</Badge>;
      case 'error':
        return <Badge variant="destructive">Error</Badge>;
      default:
        return <Badge variant="secondary">Not tested</Badge>;
    }
  };

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            {getStatusIcon()}
            AWS Backend Connection Test
          </CardTitle>
          <CardDescription>
            Test the connection between your React frontend and AWS Lambda backend
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Connection Status:</p>
              <p className="text-sm text-muted-foreground">
                API URL: {import.meta.env.VITE_API_BASE_URL || 'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/dev'}
              </p>
              <p className="text-xs text-muted-foreground">
                Full endpoint: {(import.meta.env.VITE_API_BASE_URL || 'https://qv5y9ticxe.execute-api.us-east-1.amazonaws.com/dev') + '/api/notes'}
              </p>
            </div>
            {getStatusBadge()}
          </div>

          <div className="flex gap-2">
            <Button 
              onClick={testConnection} 
              disabled={isLoading}
              className="flex items-center gap-2"
            >
              {isLoading && <Loader2 className="h-4 w-4 animate-spin" />}
              Test API Connection
            </Button>
            
            <Button 
              onClick={createTestNote} 
              disabled={isLoading || connectionStatus !== 'success'}
              variant="outline"
              className="flex items-center gap-2"
            >
              {isLoading && <Loader2 className="h-4 w-4 animate-spin" />}
              Create Test Note
            </Button>
          </div>

          {errorMessage && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-md">
              <p className="text-red-800 font-medium">Error:</p>
              <p className="text-red-600 text-sm">{errorMessage}</p>
            </div>
          )}

          {responseData && (
            <div className="p-4 bg-green-50 border border-green-200 rounded-md">
              <p className="text-green-800 font-medium">Success! API Response:</p>
              <pre className="text-green-600 text-sm mt-2 overflow-auto">
                {JSON.stringify(responseData, null, 2)}
              </pre>
            </div>
          )}

          <div className="p-4 bg-blue-50 border border-blue-200 rounded-md">
            <p className="text-blue-800 font-medium">What this test does:</p>
            <ul className="text-blue-600 text-sm mt-2 space-y-1">
              <li>• Tests GET /api/notes endpoint</li>
              <li>• Verifies CORS configuration</li>
              <li>• Checks Lambda function response</li>
              <li>• Validates data format</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
